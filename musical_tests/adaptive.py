"""PsyNet administration of a fixed-length adaptive test."""

from psynet.timeline import CodeBlock, join, while_loop

from .banks import PARAMETERS
from .scoring import METHODS, estimate_all
from .visit_state import completed_trials, save_result


def adaptive_loop(
    trial_class,
    select_item,
    *,
    label,
    language,
    num_items,
    interim_estimator,
    final_estimator,
    fix_time_credit=True,
):
    """Cue one item at a time and score the finalized trials in this visit."""
    if interim_estimator not in METHODS or final_estimator not in METHODS:
        raise ValueError(f"Select an estimator from {METHODS}")

    def history(participant):
        return completed_trials(participant, trial_class)

    def define_item(participant):
        trials = history(participant)
        theta = (
            trials[-1].var.estimates[f"ability_{interim_estimator}"] if trials else 0.0
        )
        item = select_item(participant, theta, [t.definition["id"] for t in trials])
        return {
            **item,
            "label": label,
            "language": language,
            "num": len(trials) + 1,
            "length": num_items,
            "selection_theta": theta,
            "criterion": "bOpt",
            "information": abs(item["difficulty"] - theta),
            "interim_estimator": interim_estimator,
            "final_estimator": final_estimator,
        }

    def score(participant):
        trials = history(participant)
        items = [[t.definition[key] for key in PARAMETERS] for t in trials]
        # Trial.cue finalizes these synchronous trials before this CodeBlock.
        estimates = estimate_all(items, [t.score for t in trials])
        trials[-1].var.set("estimates", estimates)
        if len(trials) == num_items:
            save_result(participant, label, estimates, final_estimator, num_items)

    return while_loop(
        label=f"{label}_items",
        condition=lambda participant: len(history(participant)) < num_items,
        logic=join(trial_class.cue(definition=define_item), CodeBlock(score)),
        expected_repetitions=num_items,
        fix_time_credit=fix_time_credit,
    )
