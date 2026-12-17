import os
from math import ceil

import psynet.experiment
from psynet.timeline import Timeline
from psynet.utils import get_translator

from musical_tests.prepare_media import MDT_V4_RELEASE
from musical_tests.psynet_mdt import MDTTrial, melodic_discrimination_test
from musical_tests.scoring import METHODS

_ = get_translator()


class Exp(psynet.experiment.Experiment):
    label = _("Melodic Discrimination Test")
    browser_capabilities = frozenset({"audio_playback"})
    timeline = Timeline(
        melodic_discrimination_test(
            media_archive_url=MDT_V4_RELEASE
            if os.environ.get("MDT_USE_GITHUB_RELEASE") == "1"
            else None
        )
    )

    test_n_bots = 3

    def test_serial_run_bots(self, bots):
        # Keep the default alternating bot, then exercise long and short runs.
        for index, bot in enumerate(bots):
            if index == 1:
                bot.run_until(lambda b: b.current_page_label == "mdt_repeat")
                credit = bot.from_db("time_credit") + bot.current_page_time_estimate
                bot.take_page(response="repeat")
                bot.run_until(lambda b: b.current_page_label == "mdt_repeat")
                bot.take_page(response="continue")
                assert bot.from_db("time_credit") == credit
            if index in (1, 2):
                for _ in range(20):
                    bot.run_until(lambda b: b.current_page_label == "mdt_trial")
                    key = bot.current_trial.definition["oddity"]
                    bot.take_page(response=str(key if index == 1 else key % 3 + 1))
            self.run_bot(bot, time_factor=self.test_time_factor)

    def test_check_bot(self, bot, **kwargs):
        super().test_check_bot(bot, **kwargs)
        trials = sorted(
            (t for t in bot.all_trials if isinstance(t, MDTTrial)), key=lambda t: t.id
        )
        assert len(trials) == 20
        assert [t.score for t in trials] in ([1, 0] * 10, [1] * 20, [0] * 20)
        assert trials[0].definition["item_index"] == 1
        assert len({t.definition["original_melody"] for t in trials}) == 20
        for num, trial in enumerate(trials, 1):
            assert trial.complete and trial.finalized
            d = trial.definition
            assert d["num"] == num
            assert isinstance(d["in_key"], bool)
            assert d["length_crotchets"] is None or isinstance(
                d["length_crotchets"], int
            )
            assert trial.time_credit_from_trial == ceil(d["duration_seconds"]) + 3
            assert trial.score == float(int(trial.answer) == d["oddity"])
            assert d["selection_theta"] == (
                trials[num - 2].var.estimates["ability_BM"] if num > 1 else 0
            )
            for method in METHODS:
                assert -4 <= trial.var.estimates[f"ability_{method}"] <= 4
                assert trial.var.estimates[f"ability_{method}_sem"] > 0
        # Check the final balance too. A fixed loop can add credit on exit.
        scored_credit = sum(t.time_credit_from_trial for t in trials)
        assert bot.time_credit == trials[0].time_credit_before_trial + scored_credit + 3
        result = bot.module_states["MDT"][0].var.result
        assert bot.var.MDT == result
        assert result["ability"] == trials[-1].var.estimates["ability_WL"]
