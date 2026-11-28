"""Reusable PsyNet modules for the MPT, CA-BAT and PIAT."""

import random
from collections import Counter

from psynet.timeline import CodeBlock, Module, join, while_loop
from psynet.trial.main import Trial

from .banks import FAMILY, FILENAME, item_bank, nearest_items
from .mdt import PARAMETERS
from .music_pages import MusicPages
from .scoring import METHODS, estimate_all

MEDIA_ROOT = "https://media.gold-msi.org/test_materials"
MPT_MEDIA = f"{MEDIA_ROOT}/MPT"
CABAT_MEDIA = f"{MEDIA_ROOT}/BAT/v1"
PIAT_MEDIA = f"{MEDIA_ROOT}/PIAT/1-0-1/mp4"


class MusicTrial(Trial):
    time_estimate = 15

    def show_trial(self, experiment, participant):
        d = self.definition
        return MusicPages(d["instrument"], d["language"]).scored(d)

    def score_answer(self, answer, definition):
        return float(int(answer) == definition["answer"])


def _module(
    instrument,
    num_items,
    take_training,
    label,
    language,
    media_dir,
    interim_estimator,
    final_estimator,
    constrain_answers,
    fix_first_item=False,
):
    pages = MusicPages(instrument, language)
    bank = item_bank(instrument)
    family = FAMILY[instrument]
    key_counts = Counter(row["answer"] for row in bank.values())
    # Every independently sampled PIAT answer plan must be playable, even all matches.
    limit = (
        len({r[family] for r in bank.values()}) if family else min(key_counts.values())
    )
    if type(num_items) is not int or not 1 <= num_items <= limit:
        raise ValueError(f"num_items must be between 1 and {limit}")
    if interim_estimator not in METHODS or final_estimator not in METHODS:
        raise ValueError(f"Select an estimator from {METHODS}")
    directory = {"mpt": "v1-1/audio/", "cabat": "audio/", "piat": ""}[instrument]
    media = media_dir.rstrip("/")
    answer_plan = f"{label}_correct_answers"

    keys = sorted(key_counts)

    def plan_answers(participant):
        participant.var.set(answer_plan, random.choices(keys, k=num_items))

    def history(participant):
        return sorted(
            (
                trial
                for trial in participant.all_trials
                if isinstance(trial, MusicTrial)
                and trial.complete
                and not trial.failed
                and trial.definition["label"] == label
            ),
            key=lambda trial: trial.id,
        )

    def define_item(participant):
        trials = history(participant)
        theta = (
            trials[-1].var.estimates[f"ability_{interim_estimator}"] if trials else 0.0
        )
        required = (
            participant.var.get(answer_plan)[len(trials)] if constrain_answers else None
        )
        candidates = nearest_items(
            instrument,
            theta,
            [t.definition["id"] for t in trials],
            required_answer=required,
            fix_first_item=fix_first_item,
        )
        row = item_bank(instrument)[random.choice(candidates)]
        return {
            **row,
            "instrument": instrument,
            "label": label,
            "language": language,
            "num": len(trials) + 1,
            "length": num_items,
            "required_answer": required,
            "selection_theta": theta,
            "criterion": "bOpt",
            "information": abs(theta - row["difficulty"]),
            "interim_estimator": interim_estimator,
            "final_estimator": final_estimator,
            "url": f"{media}/{directory}{row[FILENAME[instrument]]}",
        }

    def score(participant):
        trials = history(participant)
        items = [[t.definition[key] for key in PARAMETERS] for t in trials]
        responses = [int(t.answer) == t.definition["answer"] for t in trials]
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
                    "num_items": len(trials),
                },
            )

    return Module(
        label,
        pages.training(media, label, num_items) if take_training else [],
        CodeBlock(plan_answers) if constrain_answers else [],
        while_loop(
            label=f"{label}_items",
            condition=lambda participant: len(history(participant)) < num_items,
            logic=join(MusicTrial.cue(definition=define_item), CodeBlock(score)),
            expected_repetitions=num_items,
        ),
        pages.info({"mpt": 17, "cabat": 20, "piat": 18}[instrument]),
    )


def mistuning_perception_test(
    *,
    num_items=30,
    take_training=True,
    label="MPT",
    language="en",
    media_dir=MPT_MEDIA,
    interim_estimator="BM",
    final_estimator="WL",
    constrain_answers=False,
):
    """Mistuning Perception Test. Each scored trial uses a different song."""
    return _module(
        "mpt",
        num_items,
        take_training,
        label,
        language,
        media_dir,
        interim_estimator,
        final_estimator,
        constrain_answers,
    )


def beat_alignment_test(
    *,
    num_items=25,
    take_training=True,
    label="BAT",
    language="en",
    media_dir=CABAT_MEDIA,
    interim_estimator="BM",
    final_estimator="WL",
    constrain_answers=False,
    fix_first_item=False,
):
    """Computerised Adaptive Beat Alignment Test. Each scored trial uses a different track."""
    return _module(
        "cabat",
        num_items,
        take_training,
        label,
        language,
        media_dir,
        interim_estimator,
        final_estimator,
        constrain_answers,
        fix_first_item,
    )


def pitch_imagery_arrow_task(
    *,
    num_items=25,
    take_training=True,
    label="PIAT",
    language="en",
    media_dir=PIAT_MEDIA,
    interim_estimator="BM",
    final_estimator="WL",
):
    """Pitch Imagery Arrow Task. The target answer for each trial is sampled in advance."""
    return _module(
        "piat",
        num_items,
        take_training,
        label,
        language,
        media_dir,
        interim_estimator,
        final_estimator,
        True,
    )
