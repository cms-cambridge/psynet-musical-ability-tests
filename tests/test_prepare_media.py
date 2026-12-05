import hashlib
from zipfile import ZipFile

import pytest

from musical_tests import prepare_media


def test_archive_preparation_reuses_verified_files(tmp_path, monkeypatch):
    clips = {
        "examples/ex1.mp3": b"training clip",
        "item_bank/audio_stimuli/item.mp3": b"scored clip",
    }
    monkeypatch.setattr(
        prepare_media,
        "media_manifest",
        lambda: {
            path: hashlib.sha256(data).hexdigest() for path, data in clips.items()
        },
    )
    archive_path = tmp_path / "mdt.zip"
    destination = tmp_path / "bank"
    with ZipFile(archive_path, "w") as archive:
        for path, data in clips.items():
            archive.writestr(path, data)
        archive.writestr("../unexpected.mp3", b"file outside the manifest")

    assert prepare_media.prepare(destination, archive_url=archive_path.as_uri()) == 2
    archive_path.unlink()
    assert prepare_media.prepare(destination, archive_url=archive_path.as_uri()) == 2
    assert {
        str(path.relative_to(destination)): path.read_bytes()
        for path in destination.rglob("*.mp3")
    } == clips
    assert not (tmp_path / "unexpected.mp3").exists()


def test_archive_preparation_rejects_corrupt_clip_and_allows_retry(
    tmp_path, monkeypatch
):
    clip = "examples/ex1.mp3"
    correct_bytes = b"training clip"
    monkeypatch.setattr(
        prepare_media,
        "media_manifest",
        lambda: {clip: hashlib.sha256(correct_bytes).hexdigest()},
    )
    archive_path = tmp_path / "mdt.zip"
    destination = tmp_path / "bank"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr(clip, b"wrong clip")

    with pytest.raises(ValueError, match="Source differs from MDT v4"):
        prepare_media.prepare(destination, archive_url=archive_path.as_uri())
    assert list((destination / "examples").iterdir()) == []

    with ZipFile(archive_path, "w") as archive:
        archive.writestr(clip, correct_bytes)
    assert prepare_media.prepare(destination, archive_url=archive_path.as_uri()) == 1
