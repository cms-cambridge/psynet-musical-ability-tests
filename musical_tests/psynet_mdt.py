"""PsyNet timeline for MDT. Importing the scoring module requires no PsyNet server."""

import csv
from functools import lru_cache, partial
from importlib.resources import files

from markupsafe import Markup
from psynet.modular_page import AudioPrompt, ModularPage, PushButtonControl
from psynet.page import InfoPage
from psynet.timeline import CodeBlock, Event, Module, PageMaker, join, while_loop
from psynet.trial.main import Trial

from .mdt import PARAMETERS, item_bank, next_item
from .prepare_media import managed_media_assets
from .scoring import METHODS, estimate_all


@lru_cache(maxsize=1)
def _dictionary():
    with files("musical_tests").joinpath("data/mdt-text.csv").open(newline="") as f:
        return {r["key"]: r for r in csv.DictReader(f)}


def _text(language, number, suffix="I_0001", **values):
    row = _dictionary()[f"AMDI_{number:04d}_{suffix}_1"]
    text = row[language] or row["en"]
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    return Markup(text)


def _audio(label, url, prompt, choices, bot_answer):
    return ModularPage(
        label,
        AudioPrompt(url, prompt),
        PushButtonControl(choices, arrange_vertically=False, bot_response=bot_answer),
        events={
            name: Event(is_triggered_by="promptEnd")
            for name in ("responseEnable", "submitEnable")
        },
        time_estimate=15,
    )


class MDTTrial(Trial):
    time_estimate = 15

    def show_trial(self, experiment, participant):
        d = self.definition
        progress = _text(
            d["language"], 11, num_question=d["num"], test_length=d["length"]
        )
        prompt = progress + Markup("<br>") + _text(d["language"], 13)
        return _audio("mdt_trial", d["url"], prompt, ["1", "2", "3"], "1")

    def score_answer(self, answer, definition):
        return float(int(answer) == definition["oddity"])


def _history(participant, label):
    return sorted(
        (
            t
            for t in participant.all_trials
            if isinstance(t, MDTTrial)
            and t.complete
            and not t.failed
            and t.definition["label"] == label
        ),
        key=lambda t: t.id,
    )


def _training(media_url, language, num_items, label):
    repeat_key = f"{label}_repeat_training"

    def text(n, **kw):
        return _text(language, n, **kw)

    def example(label, file, prompt, choices, answer):
        return PageMaker(
            lambda: _audio(
                label, media_url(f"examples/{file}.mp3"), prompt, choices, answer
            ),
            time_estimate=15,
        )

    def practice(file, correct, explanation):
        def feedback(participant):
            message = (
                text(6)
                if participant.answer == correct
                else (text(10) + Markup(" ") + text(explanation))
            )
            return InfoPage(message, time_estimate=3)

        return join(
            example(
                "mdt_practice",
                file,
                text(13),
                ["1", "2", "3"],
                correct,
            ),
            PageMaker(feedback, time_estimate=3),
        )

    return join(
        CodeBlock(lambda participant: participant.var.set(repeat_key, True)),
        while_loop(
            label=f"{label}_practice",
            condition=lambda participant: participant.var.get(repeat_key),
            logic=join(
                InfoPage(text(2), time_estimate=12),
                example(
                    "mdt_example",
                    "ex1",
                    text(3),
                    [str(text(16))],
                    str(text(16)),
                ),
                InfoPage(text(4), time_estimate=3),
                practice("ex2", "3", 12),
                practice("ex3", "1", 7),
                ModularPage(
                    "mdt_repeat",
                    text(8),
                    PushButtonControl(
                        ["repeat", "continue"],
                        labels=[text(8, suffix="R_0001"), text(8, suffix="R_0002")],
                        bot_response="continue",
                    ),
                    time_estimate=3,
                ),
                CodeBlock(
                    lambda participant: participant.var.set(
                        repeat_key, participant.answer == "repeat"
                    )
                ),
            ),
            expected_repetitions=1,
        ),
        InfoPage(text(9, test_length=num_items), time_estimate=5),
    )


def melodic_discrimination_test(
    *,
    num_items=20,
    take_training=True,
    label="MDT",
    language="en",
    media_dir=None,
    media_archive_url=None,
    interim_estimator="BM",
    final_estimator="WL",
):
    """Create a timeline module. Use a distinct label for each MDT administration.

    PsyNet prepares and serves the audio by default. Supply `media_archive_url`
    to change the download source, or `media_dir` to use an existing playback URL.
    """
    n_families = len({r["original_melody"] for r in item_bank().values()})
    if type(num_items) is not int or not 1 <= num_items <= n_families:
        raise ValueError(f"num_items must be between 1 and {n_families}")
    if interim_estimator not in METHODS or final_estimator not in METHODS:
        raise ValueError(f"Select an estimator from {METHODS}")
    if language == "key" or language not in next(iter(_dictionary().values())):
        raise ValueError(f"Unknown MDT language: {language}")
    if media_dir is not None and media_archive_url is not None:
        raise ValueError("Choose either media_dir or media_archive_url")
    media_assets = (
        partial(managed_media_assets, media_archive_url) if media_dir is None else None
    )

    def media_url(path):
        if media_dir is not None:
            return f"{media_dir.rstrip('/')}/{path}"
        return module.assets[path].url

    def define_item(participant):
        trials = _history(participant, label)
        theta = (
            trials[-1].var.estimates[f"ability_{interim_estimator}"] if trials else 0.0
        )
        row = next_item(theta, [t.definition["id"] for t in trials])
        return {
            **row,
            "label": label,
            "language": language,
            "length": num_items,
            "num": len(trials) + 1,
            "criterion": "bOpt",
            "information": abs(row["difficulty"] - theta),
            "interim_estimator": interim_estimator,
            "final_estimator": final_estimator,
            "url": media_url(f"item_bank/audio_stimuli/{row['file_name']}.mp3"),
        }

    def score(participant):
        trials = _history(participant, label)
        items = [[t.definition[k] for k in PARAMETERS] for t in trials]
        responses = [int(t.answer) == t.definition["oddity"] for t in trials]
        estimates = estimate_all(items, responses)
        trials[-1].var.set("estimates", estimates)
        if len(trials) == num_items:
            key = f"ability_{final_estimator}"
            participant.var.set(
                label,
                {
                    "ability": estimates[key],
                    "ability_sem": estimates[key + "_sem"],
                    "estimator": final_estimator,
                    "num_items": num_items,
                },
            )

    module = Module(
        label,
        _training(media_url, language, num_items, label) if take_training else [],
        while_loop(
            label=f"{label}_items",
            condition=lambda participant: len(_history(participant, label)) < num_items,
            logic=join(MDTTrial.cue(definition=define_item), CodeBlock(score)),
            expected_repetitions=num_items,
        ),
        InfoPage(_text(language, 14), time_estimate=3),
        assets=media_assets,
    )
    return module
