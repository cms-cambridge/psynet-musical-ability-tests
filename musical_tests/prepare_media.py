"""Prepare the original MDT MP3s for same-origin browser playback."""

import argparse
import csv
import hashlib
import shutil
from importlib.resources import files
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ORIGIN = "https://media.gold-msi.org/test_materials/MDT/v4/"


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def prepare(destination, source=None):
    with files("musical_tests").joinpath("data/mdt-media.csv").open(newline="") as f:
        entries = list(csv.DictReader(f))
    for entry in entries:
        rel, expected = entry["path"], entry["sha256"]
        target = destination / rel
        if target.exists():
            if digest(target) != expected:
                raise ValueError(f"Existing file differs from MDT v4: {target}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if source is None:
            stream = urlopen(ORIGIN + rel, timeout=30)
        else:
            origin = source / rel
            if not origin.exists():
                origin = source / "v4" / rel
            stream = origin.open("rb")
        with stream, NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            staged = Path(temp.name)
            try:
                shutil.copyfileobj(stream, temp)
                temp.flush()
                if digest(staged) != expected:
                    raise ValueError(f"Source differs from MDT v4: {rel}")
                staged.chmod(0o644)
                staged.replace(target)
            finally:
                staged.unlink(missing_ok=True)
    return len(entries)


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
