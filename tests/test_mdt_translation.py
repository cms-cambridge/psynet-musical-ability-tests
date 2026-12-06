from importlib.resources import files
from types import SimpleNamespace

import pytest

pytest.importorskip("psynet")

import polib

from musical_tests import psynet_mdt as mdt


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

    trial = SimpleNamespace(
        definition={"num": 2, "length": 5, "language": language, "url": "/clip.mp3"}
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
