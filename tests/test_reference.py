import csv
from itertools import groupby
from pathlib import Path

import numpy as np
import pytest

from musical_tests.mdt import PARAMETERS, item_bank, nearest_items
from musical_tests.scoring import estimate_all


def test_catR_reference_histories():
    with Path(__file__).with_name("mdt_reference.csv").open() as stream:
        for _, history in groupby(csv.DictReader(stream), key=lambda r: r["pattern"]):
            ids, items, responses = [], [], []
            theta = 0
            for row in history:
                item_id = int(row["id"])
                assert item_id in nearest_items(theta, ids)
                ids.append(item_id)
                items.append([item_bank()[item_id][p] for p in PARAMETERS])
                responses.append(int(row["score"]))
                result = estimate_all(items, responses)
                for field, value in result.items():
                    np.testing.assert_allclose(
                        value,
                        float(row[field]),
                        rtol=6e-5,
                        atol=6e-5,
                        err_msg=f"{row['pattern']} #{row['trial']} {field}",
                    )
                theta = result["ability_BM"]


def test_eap_uncertainty_with_informative_history():
    result = estimate_all([[1, 0, 0.2, 0.95]] * 20, [1, 0] * 10)
    assert result["ability_EAP_posterior_sd"] < result["ability_EAP_sem"]


@pytest.mark.parametrize(
    "items,x", [([], []), ([[1, 0, 0, 1]], [2]), ([[1, 0, 0.8, 0.2]], [0])]
)
def test_invalid_history(items, x):
    with pytest.raises(ValueError):
        estimate_all(items, x)


def test_heterogeneous_four_parameter_bank():
    items = [
        [0.65, -1.2, 0.15, 0.96],
        [1.8, 0.7, 0.4, 0.88],
        [1.1, 0.1, 0, 1],
        [2.2, -2, 0.25, 0.92],
        [0.85, 1.5, 0.05, 0.99],
    ]
    result = estimate_all(items, [1, 0, 1, 1, 0])
    with Path(__file__).with_name("four_parameter_reference.csv").open() as f:
        for row in csv.DictReader(f):
            key = "ability_" + row["method"]
            assert result[key] == pytest.approx(float(row["theta"]), abs=6e-5)
            assert result[key + "_sem"] == pytest.approx(float(row["sem"]), abs=6e-5)
