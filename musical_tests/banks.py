"""Typed calibration banks and nearest-difficulty (bOpt) selection."""

import csv
from functools import lru_cache
from importlib.resources import files

PARAMETERS = ("discrimination", "difficulty", "guessing", "inattention")
FAMILY = {"mdt": "original_melody", "mpt": "song", "cabat": "track_name", "piat": None}
FILENAME = {"mdt": "file_name", "mpt": "file", "cabat": "file_name", "piat": "Filename"}


def _value(value):
    if value in ("", "NA"):
        return None
    if value in ("TRUE", "FALSE"):
        return value == "TRUE"
    try:
        return int(value)
    except ValueError:
        return float(value)


@lru_cache(maxsize=4)
def item_bank(instrument):
    """Return the calibrated source rows indexed by their original one-based ID."""
    strings = {FAMILY[instrument], FILENAME[instrument], "mistuning_direction"}
    path = files("musical_tests").joinpath(f"data/{instrument}.csv")
    with path.open(encoding="utf-8", newline="") as stream:
        return {
            int(row["id"]): {
                column: value if column in strings else _value(value)
                for column, value in row.items()
            }
            for row in csv.DictReader(stream)
        }


def nearest_items(
    instrument, theta, administered, *, required_answer=None, fix_first_item=False
):
    """Return all equally near eligible item IDs, in source bank order."""
    bank = item_bank(instrument)
    used = set(administered)
    family = FAMILY[instrument]
    heard = {bank[i][family] for i in used} if family else set()
    if fix_first_item and instrument != "cabat":
        raise ValueError("The fixed first-item pair belongs to CA-BAT")
    answer_key = "oddity" if instrument == "mdt" else "answer"
    pool = bank.values()
    if not used:
        if instrument == "mdt":
            pool = (row for row in pool if row["item_index"] == 1)
        elif fix_first_item:
            pool = (bank[23], bank[24])
    eligible = [
        row
        for row in pool
        if row["id"] not in used
        and (not family or row[family] not in heard)
        and (required_answer is None or row[answer_key] == required_answer)
    ]
    if not eligible:
        raise ValueError("No unused item satisfies the selection constraints")
    distance = min(abs(row["difficulty"] - theta) for row in eligible)
    return [row["id"] for row in eligible if abs(row["difficulty"] - theta) == distance]
