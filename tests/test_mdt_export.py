"""Exercise the independent R checker with small, synthetic PsyNet exports."""

import csv
import json
import os
import subprocess
from pathlib import Path

import pytest

from musical_tests.mdt import PARAMETERS, item_bank
from musical_tests.scoring import estimate_all

MDT_R_ROOT = os.environ.get("MDT_R_ROOT")
pytestmark = pytest.mark.skipif(not MDT_R_ROOT, reason="Set MDT_R_ROOT to MDT 2.9.2")


@pytest.fixture
def export():
    visits, trials = [], []
    with Path(__file__).with_name("mdt_reference.csv").open() as stream:
        history = [row for row in csv.DictReader(stream) if row["pattern"] == "wrong"]

    # Visit two has a result, but the participant is still on the exit page.
    # Its third WL error also exercises the relative tolerance against catR.
    for run, length in [(1, 1), (2, 3)]:
        items = []
        for num, row in enumerate(history[:length], 1):
            item = item_bank()[int(row["id"])]
            items.append([item[key] for key in PARAMETERS])
            estimates = estimate_all(items, [0] * num)
            trials.append(
                {
                    "id": len(trials) + 1,
                    "module_state_id": run,
                    "complete": True,
                    "failed": False,
                    "definition": dict(
                        item, num=num, length=length, final_estimator="WL"
                    ),
                    "answer": json.dumps(str(item["oddity"] % 3 + 1)),
                    "score": 0,
                    "vars": {"estimates": estimates},
                }
            )
        result = {
            "ability": estimates["ability_WL"],
            "ability_sem": estimates["ability_WL_sem"],
            "estimator": "WL",
            "num_items": length,
        }
        visits.append(
            {
                "id": run,
                "participant_id": 1,
                "module_id": "MDT",
                "run_index": run,
                "finished": run == 1,
                "failed": False,
                "vars": {"result": result},
            }
        )
    # Share the object so corruptions affect both copies of the latest result.
    return {
        "trial": trials,
        "module_state": visits,
        "participant": [{"id": 1, "vars": {"MDT": result}}],
    }


def check(export, directory):
    for name, rows in export.items():
        with (directory / f"{name}.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        k: json.dumps(v) if isinstance(v, dict) else v
                        for k, v in row.items()
                    }
                )
    return subprocess.run(
        [
            "Rscript",
            Path(__file__).with_name("check_mdt_export.R"),
            directory,
            MDT_R_ROOT,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def test_latest_scored_visit_before_and_after_exit(export, tmp_path):
    # A subsequent visit abandoned before scoring must not replace the result.
    visits = export["module_state"]
    visits.append(dict(visits[-1], id=3, run_index=3, vars={}))
    for finished in (False, True):
        visits[1]["finished"] = finished
        completed = check(export, tmp_path)
        assert completed.returncode == 0, completed.stderr
        assert completed.stderr.count("Verified MDT visit") == 2


@pytest.mark.parametrize(
    "error", ["estimator", "answer", "num_items", "ability", "missing_result", "stale"]
)
def test_bad_exports_fail(export, tmp_path, error):
    first, last = export["module_state"]
    last["finished"] = error != "stale"
    trial = export["trial"][-1]
    result = last["vars"]["result"]
    if error == "estimator":
        trial["definition"]["final_estimator"] = "invalid"
        result["ability"] = 99
    elif error == "answer":
        trial["answer"] = '"99"'
    elif error == "num_items":
        del result["num_items"]
    elif error == "ability":
        result["ability"] = 99
    elif error == "missing_result":
        del first["vars"]["result"]
    elif error == "stale":
        export["participant"][0]["vars"]["MDT"] = first["vars"]["result"]
    assert check(export, tmp_path).returncode != 0
