"""Item bank and selection rules for the Melodic Discrimination Test v4."""

import csv
import random
from functools import lru_cache
from importlib.resources import files

PARAMETERS = ("discrimination", "difficulty", "guessing", "inattention")
MEDIA = "/static/mdt"


@lru_cache(maxsize=1)
def item_bank():
    """Load keyed rows with the original one-based IDs and calibrated parameters."""
    result = {}
    with files("musical_tests").joinpath("data/mdt.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            for key in PARAMETERS:
                row[key] = float(row[key])
            for key in ("id", "oddity", "item_index"):
                row[key] = int(row[key])
            result[row["id"]] = row
    return result


def nearest_items(theta, administered):
    bank = item_bank()
    used = {bank[i]["original_melody"] for i in administered}
    eligible = [
        r
        for r in bank.values()
        if r["original_melody"] not in used and (administered or r["item_index"] == 1)
    ]
    if not eligible:
        raise ValueError("No unused melody remains")
    nearest = min(abs(r["difficulty"] - theta) for r in eligible)
    return [r["id"] for r in eligible if abs(r["difficulty"] - theta) == nearest]


def next_item(theta, administered):
    return item_bank()[random.choice(nearest_items(theta, administered))]
