import psynet.experiment
from psynet.timeline import Timeline

from musical_tests.psynet_tests import (
    MusicTrial,
    beat_alignment_test,
    mistuning_perception_test,
    pitch_imagery_arrow_task,
)
from musical_tests.scoring import METHODS


class Exp(psynet.experiment.Experiment):
    label = "Musical ability tests"
    browser_capabilities = frozenset({"audio_playback"})
    timeline = Timeline(
        mistuning_perception_test(),
        beat_alignment_test(),
        pitch_imagery_arrow_task(),
    )

    def test_check_bot(self, bot, **kwargs):
        for label, length, family in [
            ("MPT", 30, "song"),
            ("BAT", 25, "track_name"),
            ("PIAT", 25, None),
        ]:
            trials = sorted(
                (
                    t
                    for t in bot.all_trials
                    if isinstance(t, MusicTrial) and t.definition["label"] == label
                ),
                key=lambda t: t.id,
            )
            assert len(trials) == length
            assert len({t.definition["id"] for t in trials}) == length
            visit = bot.module_states[label][0]
            if family:
                assert len({t.definition[family] for t in trials}) == length
            else:
                assert [
                    t.definition["answer"] for t in trials
                ] == visit.var.correct_answers
            theta = 0.0
            for num, trial in enumerate(trials, start=1):
                assert trial.definition["num"] == num
                assert trial.definition["selection_theta"] == theta
                theta = trial.var.estimates["ability_BM"]
                assert trial.complete and trial.finalized
                assert trial.score == float(
                    int(trial.answer) == trial.definition["answer"]
                )
                for method in METHODS:
                    assert -4 <= trial.var.estimates[f"ability_{method}"] <= 4
                    assert trial.var.estimates[f"ability_{method}_sem"] > 0
            assert bot.var.get(label) == visit.var.result
            assert visit.var.result["ability"] == trials[-1].var.estimates["ability_WL"]
