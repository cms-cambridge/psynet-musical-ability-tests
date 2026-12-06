import hashlib
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from zipfile import ZipFile

import pytest

from musical_tests import prepare_media


def test_default_download_resumes_with_only_missing_clips(
    tmp_path, monkeypatch, capsys
):
    clips = {"examples/ex1.mp3": b"example", "examples/ex2.mp3": b"practice"}
    monkeypatch.setattr(
        prepare_media,
        "media_manifest",
        lambda: {
            path: hashlib.sha256(data).hexdigest() for path, data in clips.items()
        },
    )
    existing = tmp_path / "examples/ex1.mp3"
    existing.parent.mkdir()
    existing.write_bytes(clips["examples/ex1.mp3"])

    def open_clip(url, timeout):
        assert url == prepare_media.ORIGIN + "examples/ex2.mp3"
        return BytesIO(clips["examples/ex2.mp3"])

    monkeypatch.setattr(prepare_media, "urlopen", open_clip)
    assert prepare_media.prepare(tmp_path) == 2
    assert (tmp_path / "examples/ex2.mp3").read_bytes() == clips["examples/ex2.mp3"]
    assert "1/1 downloaded and verified" in capsys.readouterr().err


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


def test_private_github_archive_uses_authenticated_release_download(
    tmp_path, monkeypatch
):
    clip = "examples/ex1.mp3"
    audio = b"training clip"
    monkeypatch.setattr(
        prepare_media,
        "media_manifest",
        lambda: {clip: hashlib.sha256(audio).hexdigest()},
    )

    def anonymous_download(url, timeout):
        raise HTTPError(url, 404, "Not Found", {}, None)

    def authenticated_download(command, *, check):
        assert check
        assert command[:3] == ["gh", "release", "download"]
        assert (
            command[command.index("--repo") + 1]
            == "cms-cambridge/psynet-musical-ability-tests"
        )
        assert command[command.index("--pattern") + 1] == "mdt-v4.zip"
        assert command[-1] == "mdt-media-v4"
        path = Path(command[command.index("--output") + 1])
        with ZipFile(path, "w") as archive:
            archive.writestr(clip, audio)

    monkeypatch.setattr(prepare_media, "urlopen", anonymous_download)
    monkeypatch.setattr(prepare_media.subprocess, "run", authenticated_download)
    assert (
        prepare_media.prepare(tmp_path, archive_url=prepare_media.MDT_V4_RELEASE) == 1
    )
    assert (tmp_path / clip).read_bytes() == audio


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
