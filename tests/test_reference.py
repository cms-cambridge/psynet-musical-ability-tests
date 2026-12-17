import csv
import json
from itertools import groupby
from pathlib import Path

import numpy as np
import pytest

from musical_tests.mdt import PARAMETERS, item_bank, nearest_items
from musical_tests.prepare_media import media_manifest
from musical_tests.scoring import estimate_all


def test_mdt_bank_round_trips_as_typed_trial_json():
    rows = json.loads(json.dumps(list(item_bank().values())))
    assert len(rows) == 1920
    assert sum(row["in_key"] is True for row in rows) == 960
    assert sum(row["in_key"] is False for row in rows) == 960
    assert sum(row["length_crotchets"] is None for row in rows) == 720
    for row in rows:
        for key in (
            "little_id",
            "contour_dif",
            "change_note",
            "displacement",
            "length_level",
            "num_notes",
            "length_crotchets",
        ):
            if key != "length_crotchets" or row[key] is not None:
                assert type(row[key]) is int
    paths = {f"item_bank/audio_stimuli/{r['file_name']}.mp3" for r in rows}
    assert paths | {f"examples/ex{i}.mp3" for i in (1, 2, 3)} == set(media_manifest())


def test_catR_reference_histories():
    with Path(__file__).with_name("mdt_reference.csv").open() as stream:
        for _, history in groupby(csv.DictReader(stream), key=lambda r: r["pattern"]):
            ids, items, responses = [], [], []
            theta = 0
            for row in history:
                item_id = int(row["id"])
                candidates = nearest_items(theta, ids)
                assert candidates == [int(i) for i in row["candidates"].split()]
                assert item_id in candidates
                assert item_bank()[item_id]["oddity"] == int(row["answer"])
                assert item_bank()[item_id]["file_name"] == row["filename"]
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
