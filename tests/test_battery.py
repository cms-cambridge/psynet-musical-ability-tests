import csv
from itertools import groupby
from pathlib import Path

import numpy as np
import pytest

from musical_tests.banks import FILENAME, item_bank, nearest_items
from musical_tests.mdt import PARAMETERS
from musical_tests.scoring import estimate_all


def test_reference_histories():
    with Path(__file__).with_name("battery_reference.csv").open() as stream:
        histories = groupby(
            csv.DictReader(stream), lambda r: (r["instrument"], r["pattern"])
        )
        for (instrument, pattern), history in histories:
            bank = item_bank(instrument)
            ids, items, responses = [], [], []
            theta = 0.0
            for row in history:
                candidates = nearest_items(
                    instrument,
                    theta,
                    ids,
                    required_answer=int(row["required"]) if row["required"] else None,
                    fix_first_item=row["fixed"] == "TRUE",
                )
                item_id = int(row["id"])
                assert candidates == [int(i) for i in row["candidates"].split()]
                assert item_id in candidates, (instrument, pattern, row["num"])
                selected = bank[item_id]
                assert selected["answer"] == int(row["answer"])
                assert selected[FILENAME[instrument]] == row["filename"]
                ids.append(item_id)
                items.append([selected[k] for k in PARAMETERS])
                responses.append(int(row["score"]))
                estimates = estimate_all(items, responses)
                for k, value in estimates.items():
                    np.testing.assert_allclose(
                        value,
                        float(row[k]),
                        rtol=6e-5,
                        atol=6e-5,
                        err_msg=f"{instrument} {pattern} {row['num']} {k}",
                    )
                theta = estimates["ability_BM"]


@pytest.mark.parametrize(
    ("instrument", "size"), [("mpt", 2280), ("cabat", 10000), ("piat", 3600)]
)
def test_complete_banks(instrument, size):
    bank = item_bank(instrument)
    assert list(bank) == list(range(1, size + 1))
    assert len({row[FILENAME[instrument]] for row in bank.values()}) == size
    if instrument == "mpt":
        assert all(
            r["difficulty"] == r["difficulty_with_ranef"]
            and r["answer"] == r["which_mistuned"]
            for r in bank.values()
        )
        assert len({r["song"] for r in bank.values()}) == 30
    elif instrument == "cabat":
        assert len({r["track_name"] for r in bank.values()}) == 25
        assert nearest_items("cabat", 0, [], fix_first_item=True) == [23, 24]
        for key in [1, 2]:
            assert nearest_items(
                "cabat", 0, [], required_answer=key, fix_first_item=True
            ) == [22 + key]
    else:
        assert all(
            r["id"] == r["TrialNo"] and r["answer"] == r["ProbeAcc"]
            for r in bank.values()
        )


def test_exhausted_answer_key():
    bank = item_bank("piat")
    ids = [i for i, r in bank.items() if r["answer"] == 1]
    with pytest.warns(RuntimeWarning, match="content balancing"):
        candidates = nearest_items("piat", 0, ids, required_answer=1)
    assert all(bank[i]["answer"] == 0 for i in candidates)
    with pytest.raises(ValueError, match="exhausted"):
        nearest_items("piat", 0, list(bank))
