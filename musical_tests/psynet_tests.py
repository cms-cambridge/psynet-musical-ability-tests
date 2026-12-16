"""Reusable PsyNet modules for the MPT, CA-BAT and PIAT."""

import random
from collections import Counter

from psynet.timeline import CodeBlock, Module
from psynet.trial.main import Trial

from .adaptive import adaptive_loop
from .banks import FAMILY, FILENAME, item_bank, nearest_items
from .music_pages import MusicPages
from .visit_state import visit_variable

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
    directory = {"mpt": "v1-1/audio/", "cabat": "audio/", "piat": ""}[instrument]
    media = media_dir.rstrip("/")
    keys = sorted(key_counts)

    def plan_answers(participant):
        participant.module_state.var.set(
            "correct_answers", random.choices(keys, k=num_items)
        )

    def select_item(participant, theta, administered):
        required = (
            visit_variable(participant, label, "correct_answers")[len(administered)]
            if constrain_answers
            else None
        )
        candidates = nearest_items(
            instrument,
            theta,
            administered,
            required_answer=required,
            fix_first_item=fix_first_item,
        )
        row = bank[random.choice(candidates)]
        return {
            **row,
            "instrument": instrument,
            "required_answer": required,
            "url": f"{media}/{directory}{row[FILENAME[instrument]]}",
        }

    return Module(
        label,
        pages.training(media, label, num_items) if take_training else [],
        CodeBlock(plan_answers) if constrain_answers else [],
        adaptive_loop(
            MusicTrial,
            select_item,
            label=label,
            language=language,
            num_items=num_items,
            interim_estimator=interim_estimator,
            final_estimator=final_estimator,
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
