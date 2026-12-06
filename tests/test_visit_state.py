from types import SimpleNamespace

from musical_tests.visit_state import completed_trials, save_result, visit_variable


class Variables(dict):
    def set(self, key, value):
        self[key] = value


class ScoredTrial(SimpleNamespace):
    pass


def test_history_uses_completed_trials_from_one_visit_in_order():
    first = ScoredTrial(id=4, module_state_id=2, complete=True, failed=False)
    second = ScoredTrial(id=6, module_state_id=2, complete=True, failed=False)
    participant = SimpleNamespace(
        module_state=SimpleNamespace(id=2),
        all_trials=[
            second,
            ScoredTrial(id=1, module_state_id=1, complete=True, failed=False),
            ScoredTrial(id=5, module_state_id=2, complete=True, failed=True),
            ScoredTrial(id=7, module_state_id=2, complete=False, failed=False),
            SimpleNamespace(id=8, module_state_id=2, complete=True, failed=False),
            first,
        ],
    )
    assert completed_trials(participant, ScoredTrial) == [first, second]


def test_results_are_retained_per_visit_and_latest_result_stays_available():
    first = SimpleNamespace(var=Variables())
    second = SimpleNamespace(var=Variables())
    participant = SimpleNamespace(module_state=first, var=Variables())
    save_result(participant, "MDT", {"ability_WL": 0.4, "ability_WL_sem": 0.2}, "WL", 2)
    participant.module_state = second
    save_result(
        participant, "MDT", {"ability_WL": -0.3, "ability_WL_sem": 0.1}, "WL", 2
    )
    assert first.var["result"]["ability"] == 0.4
    assert second.var["result"]["ability"] == -0.3
    assert participant.var["MDT"] == second.var["result"]


def test_legacy_state_is_used_only_if_visit_has_no_value():
    participant = SimpleNamespace(
        module_state=SimpleNamespace(var=Variables(repeat_training=False)),
        var=Variables(MPT_repeat_training=True, MPT_correct_answers=[2, 1]),
    )
    assert visit_variable(participant, "MPT", "repeat_training") is False
    assert visit_variable(participant, "MPT", "correct_answers") == [2, 1]
