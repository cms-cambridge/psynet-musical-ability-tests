import os

import psynet.experiment
from psynet.timeline import Timeline
from psynet.utils import get_translator

from musical_tests.prepare_media import MDT_V4_RELEASE
from musical_tests.psynet_mdt import MDTTrial, melodic_discrimination_test
from musical_tests.scoring import METHODS

_ = get_translator()


class Exp(psynet.experiment.Experiment):
    label = _("Melodic Discrimination Test")
    browser_capabilities = {"audio_playback"}
    timeline = Timeline(
        melodic_discrimination_test(
            media_archive_url=MDT_V4_RELEASE
            if os.environ.get("MDT_USE_GITHUB_RELEASE") == "1"
            else None
        )
    )

    def test_check_bot(self, bot, **kwargs):
        trials = sorted(
            (t for t in bot.all_trials if isinstance(t, MDTTrial)), key=lambda t: t.id
        )
        assert len(trials) == 20
        assert trials[0].definition["item_index"] == 1
        assert len({t.definition["original_melody"] for t in trials}) == 20
        for trial in trials:
            assert trial.complete and trial.finalized
            for method in METHODS:
                assert -4 <= trial.var.estimates[f"ability_{method}"] <= 4
                assert trial.var.estimates[f"ability_{method}_sem"] > 0
        result = bot.module_states["MDT"][0].var.result
        assert bot.var.MDT == result
        assert result["ability"] == trials[-1].var.estimates["ability_WL"]
