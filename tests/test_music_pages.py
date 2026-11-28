import pytest

pytest.importorskip("psynet")

from musical_tests.music_pages import MusicPages, dictionary
from musical_tests.psynet_tests import (
    beat_alignment_test,
    mistuning_perception_test,
    pitch_imagery_arrow_task,
)


@pytest.mark.parametrize(
    ("factory", "kwargs"),
    [
        (mistuning_perception_test, {"num_items": 31}),
        (beat_alignment_test, {"num_items": 26}),
        (pitch_imagery_arrow_task, {"num_items": 1801}),
        (mistuning_perception_test, {"num_items": True}),
        (beat_alignment_test, {"language": "key"}),
        (pitch_imagery_arrow_task, {"final_estimator": "unknown"}),
    ],
)
def test_invalid_configuration(factory, kwargs):
    with pytest.raises(ValueError):
        factory(**kwargs)


@pytest.mark.parametrize(
    ("instrument", "expected"), [("mpt", 11), ("cabat", 9), ("piat", 5)]
)
def test_translations_render_for_every_language(instrument, expected):
    languages = set(next(iter(dictionary(instrument).values()))) - {"key"}
    assert len(languages) == expected
    for language in languages:
        pages = MusicPages(instrument, language)
        page = pages.scored(
            {"num": 2, "length": 5, "url": "https://example.org/clip?a=1&b=2"}
        )
        html = str(page.prompt.text)
        assert "{{" not in html
        assert "2" in html and "5" in html
        assert "a=1&amp;b=2" in html
        assert all(str(label).strip() for label in pages.labels())
        pages.training("/static/media", "example", 5)


def test_piat_accepts_the_largest_guaranteed_length():
    pitch_imagery_arrow_task(num_items=1800, take_training=False)
