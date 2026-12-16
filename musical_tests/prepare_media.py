"""Prepare the original MDT MP3s for same-origin browser playback."""

import argparse
import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache, partial
from importlib.resources import files
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import unquote
from urllib.request import urlopen
from zipfile import ZipFile

ORIGIN = "https://media.gold-msi.org/test_materials/MDT/v4/"
MDT_V4_RELEASE = (
    "https://github.com/cms-cambridge/psynet-musical-ability-tests"
    "/releases/download/mdt-media-v4/mdt-v4.zip"
)
_GITHUB_RELEASE_ASSET = re.compile(
    r"https://github\.com/([\w.-]+/[\w.-]+)/releases/download/([^/?#]+)/([\w.-]+)"
)


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=1)
def _recordings():
    with files("musical_tests").joinpath("data/mdt-media.csv").open(newline="") as f:
        return {row["path"]: row for row in csv.DictReader(f)}


def media_manifest():
    return {path: row["sha256"] for path, row in _recordings().items()}


def duration_seconds(path):
    """Duration of the original MDT v4 recording, independent of its playback URL."""
    return float(_recordings()[path]["duration_seconds"])


def _install(stream, target, expected):
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        staged = Path(temp.name)
        try:
            shutil.copyfileobj(stream, temp)
            temp.flush()
            if digest(staged) != expected:
                raise ValueError(f"Source differs from MDT v4: {target.name}")
            staged.chmod(0o644)
            staged.replace(target)
        finally:
            staged.unlink(missing_ok=True)


def _download_clip(destination, rel, expected):
    with urlopen(ORIGIN + rel, timeout=30) as stream:
        _install(stream, destination / rel, expected)


def _download_archive(url, path):
    try:
        with urlopen(url, timeout=60) as response, path.open("wb") as output:
            shutil.copyfileobj(response, output)
        return
    except HTTPError as error:
        release = _GITHUB_RELEASE_ASSET.fullmatch(url)
        if release is None or error.code not in (403, 404):
            raise
        error.close()

    repository, tag, filename = release.groups()
    try:
        subprocess.run(
            [
                "gh",
                "release",
                "download",
                "--repo",
                repository,
                "--pattern",
                filename,
                "--output",
                str(path),
                "--",
                unquote(tag),
            ],
            check=True,
        )
    except FileNotFoundError as error:
        raise RuntimeError(
            "Install GitHub CLI and sign in with gh auth login to download the private MDT release."
        ) from error
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"Could not download {filename} from {repository}. "
            "Check that GitHub CLI is authenticated and can read the repository."
        ) from error


def prepare(destination, source=None, *, archive_url=None):
    """Populate a directory with the original recordings, verified by file."""
    if source is not None and archive_url is not None:
        raise ValueError("Choose either a local source or an MDT archive URL")

    manifest = media_manifest()
    missing = {}
    for rel, expected in manifest.items():
        target = destination / rel
        if not target.exists():
            missing[rel] = expected
        elif digest(target) != expected:
            raise ValueError(f"Existing file differs from MDT v4: {target}")
    if missing and archive_url:
        print(
            f"Downloading the MDT v4 archive ({len(missing):,} to verify)…",
            file=sys.stderr,
            flush=True,
        )
        with TemporaryDirectory() as staging:
            download = Path(staging) / "mdt.zip"
            _download_archive(archive_url, download)
            with ZipFile(download) as archive:
                absent = missing.keys() - set(archive.namelist())
                if absent:
                    raise ValueError(f"MDT v4 archive is missing {min(absent)}")
                for rel, expected in missing.items():
                    with archive.open(rel) as stream:
                        _install(stream, destination / rel, expected)
        print(
            "Verified the missing MDT audio from the archive.",
            file=sys.stderr,
            flush=True,
        )
    elif missing and source is None:
        total = len(missing)
        print(
            f"Downloading MDT audio from Gold-MSI ({total:,} remaining)…",
            file=sys.stderr,
            flush=True,
        )
        with ThreadPoolExecutor(max_workers=8) as pool:
            download = partial(_download_clip, destination)
            for count, _ in enumerate(
                pool.map(download, missing.keys(), missing.values()), 1
            ):
                if count % 100 == 0 or count == total:
                    print(
                        f"MDT audio · {count:,}/{total:,} downloaded and verified",
                        file=sys.stderr,
                        flush=True,
                    )
    elif source is not None:
        for rel, expected in missing.items():
            origin = source / rel
            if not origin.exists():
                origin = source / "v4" / rel
            with origin.open("rb") as stream:
                _install(stream, destination / rel, expected)
    return len(manifest)


def managed_media_assets(archive_url=None):
    """Prepare the shared MDT bank when PsyNet stages the module's assets."""
    from psynet.asset import asset

    cache = Path(
        os.environ.get("MDT_MEDIA_CACHE", "~/.cache/musical-tests/mdt-v4")
    ).expanduser()
    prepare(cache, archive_url=archive_url)
    return {rel: asset(cache / rel) for rel in media_manifest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="Experiment's static/mdt directory"
    )
    parser.add_argument("--source", type=Path, help="Read from an existing MDT v4 bank")
    args = parser.parse_args()
    print(f"Verified {prepare(args.destination, args.source)} MDT audio files.")


if __name__ == "__main__":
    main()
