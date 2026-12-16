"""Item bank and selection rules for the Melodic Discrimination Test v4."""

import random

from . import banks

PARAMETERS = banks.PARAMETERS
MEDIA = "/static/mdt"


def item_bank():
    """Load keyed rows with the original one-based IDs and calibrated parameters."""
    return banks.item_bank("mdt")


def nearest_items(theta, administered):
    return banks.nearest_items("mdt", theta, administered)


def next_item(theta, administered):
    return item_bank()[random.choice(nearest_items(theta, administered))]
