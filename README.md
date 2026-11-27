# PsyNet musical ability tests

The Melodic Discrimination Test (MDT) is the first instrument in this package. It uses the original 1,920-item v4 bank, a three-alternative audio task, and a default length of 20 scored trials. An example experiment runs the instructions, worked example, two practice questions with feedback and the adaptive test. Participants can repeat the training. The module takes the original dictionary language codes, defaulting to English.

For a new port or a change to an experiment, start with the [contributor and agent instructions](AGENTS.md). They link to the PsyNet skills for the version this project uses.

## Run the example locally

In a Python 3.12 PsyNet experiment environment with local PostgreSQL and Redis available, run the following from this checkout. The example pins the PsyNet revision used for the bot test.

```sh
python -m pip install -r examples/mdt/requirements.txt -c examples/mdt/constraints.txt
python -m pip install -e .
cd examples/mdt
python -m musical_tests.prepare_media static/mdt
EXP_MAX_SIZE_MB=1250 psynet debug local --isolated
```

The preparation command retrieves the original MP3s from the Gold-MSI host. It verifies all 1,923 files against the SHA-256 manifest and can resume. To copy from an existing bank, append `--source /path/to/test-materials`. This accepts both the hosted layout and the historic layout with `examples/` beside `v4/item_bank/`. The local size override accommodates the 1.18 GB stimulus bank. Media are excluded from Git. The example serves them from the experiment origin so browser audio decoding works. Alternatively, pass a `media_dir` URL on a server configured for cross-origin media requests. For a deployed experiment, include the Python package in its runtime environment as well.

## Use MDT in a battery

```python
from psynet.timeline import Timeline
from musical_tests.psynet_mdt import melodic_discrimination_test

timeline = Timeline(melodic_discrimination_test())
```

The default interim estimator is BM. The default final estimator is WL. Set `interim_estimator` and `final_estimator` independently to ML, BM, EAP or WL. Other arguments include `num_items`, `take_training`, `language`, `label` and `media_dir`. Use a unique label for each administration. The first draw uses the original first-item pool. Subsequent draws exclude previously heard melody families. Exact ties under the nearest-difficulty rule are sampled uniformly. A requested length must fit the available families.

Scored PsyNet trials retain the item ID, calibrated parameters, source melody, answer key, stimulus path, participant answer and binary score. The trial's `var.estimates` contains each `ability_METHOD` and `ability_METHOD_sem`. The participant variable named by the label (default `MDT`) contains the chosen final ability, SEM, estimator and actual length.

## Score existing responses

```python
from musical_tests.scoring import estimate_all

items = [[1.31, -0.2, 1/3, 1], [1.31, 0.4, 1/3, 1]]
estimates = estimate_all(items, [1, 0])
```

Each row contains discrimination, difficulty, lower asymptote and upper asymptote. The historical bank calls the last column `inattention`; its values are upper asymptotes. Scoring uses the logistic metric, a standard normal prior, catR's default ability bounds of −4 and +4, and 33-point trapezoidal quadrature for EAP.

**EAP uncertainty.** The historical psychTestRCAT exporter calls `semTheta` without passing the response vector. For compatibility, `ability_EAP_sem` reproduces that result. For posterior uncertainty given the responses, use `ability_EAP_posterior_sd`. For the other estimators the exported SEM is catR's classic SEM.

## Verify

```sh
python -m pytest tests
cd examples/mdt
EXP_MAX_SIZE_MB=1250 psynet test local
```

The reference data contain synthetic responses. Four complete adaptive histories cover all-correct, all-incorrect, mixed and alternating answers. At each step the tests check that the R-selected ID is among the Python candidates and compare the estimates and errors with catR 3.17. A separate fixture varies all four item parameters. To regenerate the fixtures from the repository root, run `Rscript tests/generate_reference.R` with catR 3.17 installed. Runtime scoring requires only NumPy and SciPy.

## Instrument and source

Cite the [original MDT study](https://doi.org/10.1038/s41598-017-03586-z) and record the port revision when reporting results. The calibration bank and instructions come from [MDT 2.9.2](https://github.com/pmcharrison/mdt/tree/bd99867) and retain the accompanying MIT notice in `musical_tests/data/LICENSE.md`. The scoring reference is [psychTestRCAT 1.6.2](https://github.com/pmcharrison/psychTestRCAT/tree/a30ab2e37c044c7eee7982434a3837cc925f1702) with [catR 3.17](https://cran.r-project.org/package=catR).
