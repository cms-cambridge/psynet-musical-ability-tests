"""Calibrated banks and bOpt selection for MPT, CA-BAT and PIAT."""

import csv
import warnings
from functools import lru_cache
from importlib.resources import files

FAMILY = {"mpt": "song", "cabat": "track_name", "piat": None}
FILENAME = {"mpt": "file", "cabat": "file_name", "piat": "Filename"}


def _value(value):
    if value == "":
        return None
    if value in ("TRUE", "FALSE"):
        return value == "TRUE"
    try:
        return int(value)
    except ValueError:
        return float(value)


@lru_cache(maxsize=3)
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
    pool = (bank[i] for i in (23, 24)) if fix_first_item and not used else bank.values()
    eligible = [
        row
        for row in pool
        if row["id"] not in used
        and (not family or row[family] not in heard)
        and (required_answer is None or row["answer"] == required_answer)
    ]
    if not eligible:
        # A very long PIAT can exhaust one key. Never repeat an administered row.
        eligible = [row for i, row in bank.items() if i not in used]
        if not eligible:
            raise ValueError("The item bank is exhausted")
        warnings.warn(
            "No item satisfies content balancing; using the unused bank",
            RuntimeWarning,
            stacklevel=2,
        )
    distance = min(abs(row["difficulty"] - theta) for row in eligible)
    return [row["id"] for row in eligible if abs(row["difficulty"] - theta) == distance]
