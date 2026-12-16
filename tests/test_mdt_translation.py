from importlib.resources import files
from types import SimpleNamespace

import pytest

pytest.importorskip("psynet")

import polib
from psynet.timeline import Timeline
from psynet.translation.check import assert_variable_names_match
from psynet.translation.utils import po_to_dict

from musical_tests import psynet_mdt as mdt
from musical_tests.prepare_media import duration_seconds


@pytest.mark.parametrize("language", sorted(mdt.MDT_LANGUAGES))
def test_catalog_covers_mdt_messages_and_renders_trial(language):
    translate = mdt._mdt_translator(language)
    locales = files("musical_tests").joinpath("locales")
    template = polib.pofile(locales.joinpath("musical_tests.pot").read_text())
    if language != "en":
        catalog = polib.pofile(
            locales.joinpath(language, "LC_MESSAGES", "musical_tests.po").read_text()
        )
        assert {entry.msgid for entry in catalog.translated_entries()} == {
            entry.msgid for entry in template
        }
        for entry in catalog:
            assert translate(entry.msgid) == entry.msgstr
        assert_variable_names_match(po_to_dict(template), po_to_dict(catalog))

    trial = SimpleNamespace(
        definition={
            "num": 2,
            "length": 5,
            "language": language,
            "url": "/clip.mp3",
            "file_name": mdt.item_bank()[1]["file_name"],
            "oddity": 3,
        }
    )
    page = mdt.MDTTrial.show_trial(trial, None, None)
    assert "2" in page.prompt.text and "5" in page.prompt.text
    assert "{NUM_QUESTION}" not in page.prompt.text
    assert "{TEST_LENGTH}" not in page.prompt.text
    assert page.prompt.text.endswith(translate("Which melody was the odd one out?"))


@pytest.mark.parametrize(
    ("deployment_locale", "language", "expected"),
    [
        ("fr", None, "fr"),
        ("fr", "en", "en"),
        ("de", "de_f", "de_f"),
        ("nl", None, "en"),
    ],
)
def test_mdt_uses_deployment_locale_or_explicit_override(
    monkeypatch, deployment_locale, language, expected
):
    monkeypatch.setattr(mdt, "get_locale", lambda: deployment_locale)
    module = mdt.melodic_discrimination_test(
        language=language, take_training=False, media_dir="https://example.org"
    )
    assert module.elts[-1].content == mdt._mdt_translator(expected)(
        "You finished the test!"
    )


def test_scored_and_practice_time_includes_playback_and_response():
    def estimate(training, count):
        module = mdt.melodic_discrimination_test(
            take_training=training, num_items=count, media_dir="/static/mdt"
        )
        return Timeline(module).estimated_completion_time(9)

    durations = {
        row["id"]: duration_seconds(f"item_bank/audio_stimuli/{row['file_name']}.mp3")
        for row in mdt.item_bank().values()
    }
    assert min(durations.values()) > 0
    for choose in (min, max):
        item = choose(durations, key=durations.get)
        row = mdt.item_bank()[item]
        trial = SimpleNamespace(
            definition=dict(row, num=1, length=20, language="en", url="/clip.mp3")
        )
        page = mdt.MDTTrial.show_trial(trial, None, None)
        assert 3 <= page.time_estimate - durations[item] < 4
    mean_duration = sum(durations.values()) / len(durations)
    assert 3 <= estimate(False, 2) - estimate(False, 1) - mean_duration < 4
    practice = sum(duration_seconds(f"examples/ex{i}.mp3") for i in (1, 2, 3))
    assert estimate(True, 1) - estimate(False, 1) >= practice + 9
