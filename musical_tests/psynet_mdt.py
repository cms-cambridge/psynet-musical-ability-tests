"""PsyNet timeline for MDT. Importing the scoring module requires no PsyNet server."""

from functools import lru_cache, partial
from importlib.resources import files
from math import ceil
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from markupsafe import Markup
from psynet.modular_page import AudioPrompt, ModularPage, PushButtonControl
from psynet.page import InfoPage
from psynet.timeline import CodeBlock, Event, Module, PageMaker, join, while_loop
from psynet.trial.main import Trial
from psynet.utils import get_locale, get_translator, null_translator

from .adaptive import adaptive_loop
from .mdt import item_bank, next_item
from .prepare_media import duration_seconds, managed_media_assets
from .visit_state import visit_variable

MDT_LANGUAGES = frozenset({"de", "de_f", "en", "es", "fr", "it", "lv", "pt", "ru"})
RESPONSE_SECONDS = 3


@lru_cache(maxsize=len(MDT_LANGUAGES))
def _mdt_translator(language):
    if language == "en":
        return null_translator

    # PsyNet compiles the catalog beside the PO file. An installed package
    # may be read-only, so compile in a temporary directory and cache the
    # translator, which keeps the loaded catalog in memory.
    catalog = Path(language, "LC_MESSAGES", "musical_tests.po")
    source = files("musical_tests").joinpath("locales", *catalog.parts)
    with TemporaryDirectory(prefix="psynet-mdt-") as directory:
        target = Path(directory) / catalog
        target.parent.mkdir(parents=True)
        target.write_bytes(source.read_bytes())
        return get_translator(
            locale=language, namespace="musical_tests", locales_dir=directory
        )


def _stimulus_path(row):
    return f"item_bank/audio_stimuli/{row['file_name']}.mp3"


def _audio_time(seconds):
    return ceil(seconds) + RESPONSE_SECONDS


def _audio(label, url, prompt, choices, bot_answer, time_estimate):
    return ModularPage(
        label,
        AudioPrompt(url, prompt),
        PushButtonControl(choices, arrange_vertically=False, bot_response=bot_answer),
        events={
            name: Event(is_triggered_by="promptEnd")
            for name in ("responseEnable", "submitEnable")
        },
        time_estimate=time_estimate,
    )


class MDTTrial(Trial):
    # The timeline needs an estimate before the adaptive item is known.
    # Each page credits its own recording length, which varies by item.
    time_estimate = _audio_time(
        mean(duration_seconds(_stimulus_path(row)) for row in item_bank().values())
    )
    check_time_credit_received = False

    def show_trial(self, experiment, participant):
        d = self.definition
        _ = _mdt_translator(d["language"])
        progress = Markup(
            _(
                "Question <strong>{NUM_QUESTION}</strong> "
                "out of <strong>{TEST_LENGTH}</strong>"
            )
        ).format(NUM_QUESTION=d["num"], TEST_LENGTH=d["length"])
        prompt = progress + Markup("<br>") + _("Which melody was the odd one out?")
        # Alternate correct and incorrect answers to exercise both scoring paths.
        key = d["oddity"]
        bot_answer = str(key if d["num"] % 2 else key % 3 + 1)
        seconds = d.get("duration_seconds")
        if seconds is None:  # Existing trials can predate the duration field.
            seconds = duration_seconds(_stimulus_path(d))
        return _audio(
            "mdt_trial",
            d["url"],
            prompt,
            ["1", "2", "3"],
            bot_answer,
            _audio_time(seconds),
        )

    def score_answer(self, answer, definition):
        return float(int(answer) == definition["oddity"])


def _training(media_url, language, num_items, label):
    _ = _mdt_translator(language)
    next_button = _("Next")

    def example(label, file, prompt, choices, answer):
        path = f"examples/{file}.mp3"
        estimate = _audio_time(duration_seconds(path))
        return PageMaker(
            lambda: _audio(label, media_url(path), prompt, choices, answer, estimate),
            time_estimate=estimate,
        )

    def practice(file, correct, explanation):
        def feedback(participant):
            message = (
                Markup(_("<strong>Correct!</strong>"))
                if participant.answer == correct
                else Markup(_("<strong>Incorrect.</strong>")) + " " + explanation
            )
            return InfoPage(message, time_estimate=3)

        return join(
            example(
                "mdt_practice",
                file,
                _("Which melody was the odd one out?"),
                ["1", "2", "3"],
                correct,
            ),
            PageMaker(feedback, time_estimate=3),
        )

    return join(
        CodeBlock(
            lambda participant: participant.module_state.var.set(
                "repeat_training", True
            )
        ),
        while_loop(
            label=f"{label}_practice",
            condition=lambda participant: visit_variable(
                participant, label, "repeat_training"
            ),
            logic=join(
                InfoPage(
                    Markup(
                        _(
                            "<p>For each question of this test, you will hear "
                            "three versions of the same tune.</p>\n"
                            "<p>Each version will be at a <strong>different pitch</strong>, "
                            "essentially the same tune but played one step higher each time.</p>\n"
                            "<p>One of these three versions will be an <strong>odd one out</strong> "
                            "– one of its notes will have been changed.</p>\n"
                            "<p>Your task is to identify which one was the odd one out.</p>\n"
                        )
                    ),
                    time_estimate=12,
                ),
                example(
                    "mdt_example",
                    "ex1",
                    _("In this example, the second melody is the odd one out."),
                    [next_button],
                    next_button,
                ),
                InfoPage(
                    Markup(
                        _(
                            "<p>Now you will try a couple of practice questions yourself.</p>\n"
                            "<p>You won’t have heard any of these melodies before.</p>\n"
                        )
                    ),
                    time_estimate=3,
                ),
                practice("ex2", "3", _("The third melody was the odd one out.")),
                practice("ex3", "1", _("The first melody was the odd one out.")),
                ModularPage(
                    "mdt_repeat",
                    _(
                        "Do you want to go back to see the instructions "
                        "and practice questions again?"
                    ),
                    PushButtonControl(
                        ["repeat", "continue"],
                        labels=[_("Yes, go back"), _("No, I’m ready to continue")],
                        bot_response="continue",
                    ),
                    time_estimate=3,
                ),
                CodeBlock(
                    lambda participant: participant.module_state.var.set(
                        "repeat_training", participant.answer == "repeat"
                    )
                ),
            ),
            expected_repetitions=1,
            fix_time_credit=True,  # Repeating practice earns no extra credit.
        ),
        InfoPage(
            Markup(
                _(
                    "<p>You are about to start the main test, where you will answer "
                    "{TEST_LENGTH} questions similar to the ones that you’ve just tried.</p>\n"
                    "<p>Don’t worry if you find some questions difficult - "
                    "if you really don’t know the answer, just give your best guess.</p>\n"
                )
            ).format(TEST_LENGTH=num_items),
            time_estimate=5,
        ),
    )


def melodic_discrimination_test(
    *,
    num_items=20,
    take_training=True,
    label="MDT",
    language=None,
    media_dir=None,
    media_archive_url=None,
    interim_estimator="BM",
    final_estimator="WL",
):
    """Create a timeline module. Use a distinct label for each MDT administration.

    PsyNet prepares and serves the audio by default. Supply `media_archive_url`
    to change the download source, or `media_dir` to use an existing playback URL.
    By default MDT uses the deployment's locale when available, or English.
    Supply `language` to override the locale for this module.
    """
    n_families = len({r["original_melody"] for r in item_bank().values()})
    if type(num_items) is not int or not 1 <= num_items <= n_families:
        raise ValueError(f"num_items must be between 1 and {n_families}")
    if language is None:
        locale = get_locale()
        language = locale if locale in MDT_LANGUAGES else "en"
    elif language not in MDT_LANGUAGES:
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

    def select_item(participant, theta, administered):
        row = next_item(theta, administered)
        path = _stimulus_path(row)
        return {
            **row,
            "url": media_url(path),
            "duration_seconds": duration_seconds(path),
        }

    _ = _mdt_translator(language)
    module = Module(
        label,
        _training(media_url, language, num_items, label) if take_training else [],
        adaptive_loop(
            MDTTrial,
            select_item,
            label=label,
            language=language,
            num_items=num_items,
            interim_estimator=interim_estimator,
            final_estimator=final_estimator,
            # Credit each selected recording, even when the run exceeds the mean.
            fix_time_credit=False,
        ),
        InfoPage(_("You finished the test!"), time_estimate=3),
        assets=media_assets,
    )
    return module
