"""Adaptive state shared by the musical test modules."""


def completed_trials(participant, trial_class):
    visit_id = participant.module_state.id
    return sorted(
        (
            trial
            for trial in participant.all_trials
            if isinstance(trial, trial_class)
            and trial.module_state_id == visit_id
            and trial.complete
            and not trial.failed
        ),
        key=lambda trial: trial.id,
    )


def visit_variable(participant, label, key):
    value = participant.module_state.var.get(key)
    if value is None:
        # An administration already underway may predate visit-local state.
        return participant.var.get(f"{label}_{key}")
    return value


def save_result(participant, label, estimates, estimator, num_items):
    key = f"ability_{estimator}"
    result = {
        "ability": estimates[key],
        "ability_sem": estimates[key + "_sem"],
        "estimator": estimator,
        "num_items": num_items,
    }
    participant.module_state.var.set("result", result)
    participant.var.set(label, result)
