# PsyNet musical ability tests

This package provides four reusable PsyNet timeline modules. Each uses its original calibrated item bank, instructions, worked examples and repeatable practice with feedback. The default language is English.

| Instrument | Bank | Default scored trials | Participant task |
| --- | ---: | ---: | --- |
| Melodic Discrimination Test (MDT) | 1,920 | 20 | Pick the odd melody out of three. |
| Mistuning Perception Test (MPT) | 2,280 | 30 | Pick the clip with the out-of-tune vocal. |
| Computerised Adaptive Beat Alignment Test (CA-BAT) | 10,000 | 25 | Pick the clip with the beeps on the beat. |
| Pitch Imagery Arrow Task (PIAT) | 3,600 | 25 | Follow the arrows and judge whether the probe matches the imagined pitch. |

For a new port or a change to an experiment, start with the [contributor and agent instructions](AGENTS.md). They link to the PsyNet skills for the version this project uses.

## Run MPT, CA-BAT and PIAT

The [battery example](examples/battery/experiment.py) runs the three modules in sequence. With Python 3.12, PostgreSQL and Redis available, run this from the checkout.

```sh
python -m pip install -r examples/battery/requirements.txt -c examples/battery/constraints.txt
python -m pip install -e .
cd examples/battery
psynet debug local --isolated
```

To use an individual test or choose the order, import its factory into your experiment.

```python
from psynet.timeline import Timeline
from musical_tests.psynet_tests import (
    beat_alignment_test, mistuning_perception_test, pitch_imagery_arrow_task,
)

timeline = Timeline(
    mistuning_perception_test(),
    beat_alignment_test(fix_first_item=True),
    pitch_imagery_arrow_task(num_items=10, label="PIAT_short"),
)
```

All three accept `num_items`, `take_training`, `label`, `language`, `media_dir`, `interim_estimator` and `final_estimator`. Give each administration a unique label. During scored trials the default interim estimator is BM and the final estimator is WL. ML, BM, EAP and WL can each be used at either stage. Selection uses the original nearest-difficulty rule (`bOpt`) with uniform draws among tied eligible items. These modules implement the standard-normal prior used by the published configurations.

- **MPT** uses difficulty including the song effects and presents each song at most once. Set `constrain_answers=True` to draw the required answer position independently for each trial before the test starts. Languages are `de`, `en`, `fr`, `da`, `ru`, `nl`, `it`, `es`, `de_f`, `lv` and `pt`.
- **CA-BAT** uses the bank difficulty excluding track effects and presents each track at most once. It also accepts `constrain_answers=True`. Set `fix_first_item=True` to restrict the first draw to the original pair of items 23 and 24. Both options default to false. Its default result label is `BAT`. Languages are `de`, `en`, `fr`, `ru`, `es`, `nl`, `it`, `lv` and `pt`.
- **PIAT** independently draws the required match/no-match key for each trial with replacement and excludes previously administered items. The participant variable `<label>_correct_answers` stores the plan. Scored answers use `"1"` for Match and `"0"` for No match. Languages are `en`, `de`, `tr`, `it` and `lv`.

MPT and CA-BAT lengths must fit the available songs or tracks. PIAT accepts up to 1,800 trials, the number of unique items available for either answer key. This ensures even an all-match or all-no-match schedule can run to completion. Each scored trial stores the required key and the key of the selected item.

The default media roots are the original Gold-MSI hosts. The browser attempts playback when a trial starts and provides a play button if a browser gesture is required. Answers open after the clip finishes. For a local or institutional mirror, pass its root URL as `media_dir` and retain the following paths.

| Instrument | Training | Scored items |
| --- | --- | --- |
| MPT | `training/*.mp3` | `v1-1/audio/*.mp3` |
| CA-BAT | `practice-items/*.mp3` | `audio/*.mp3` |
| PIAT | MP4s at the root | MP4s at the root |

The battery streams its clips and requires no media download step. When building its deployment image, first run `python -m pip wheel --no-deps . --wheel-dir examples/battery` from the repository root. The example image installs that wheel, including the calibration banks and translations.

## Run the MDT example locally

In a Python 3.12 PsyNet experiment environment with local PostgreSQL and Redis available, run the following from this checkout. The example pins the PsyNet revision used for the bot test. For the first launch, install the GitHub CLI and sign in with `gh auth login` using an account that can read this private repository. CI can supply `GH_TOKEN` with repository Contents read access.

```sh
python -m pip install -r examples/mdt/requirements.txt -c examples/mdt/constraints.txt
python -m pip install -e .
cd examples/mdt
psynet debug local --isolated
```

PsyNet prepares the audio as part of launch. On a cache miss the example fetches the [MDT v4 release archive](https://github.com/cms-cambridge/psynet-musical-ability-tests/releases/tag/mdt-media-v4) and verifies all 1,923 recordings against the bundled SHA-256 manifest. The 1.09 GiB source cache lives at `~/.cache/musical-tests/mdt-v4` on the machine launching the experiment. Set `MDT_MEDIA_CACHE` to use another directory outside the experiment. You can prefill it with `python -m musical_tests.prepare_media "$MDT_MEDIA_CACHE" --source /path/to/test-materials`. This accepts both the hosted layout and the historic layout with `examples/` beside `v4/item_bank/`.

PsyNet registers the MP3s as managed assets. Later launches reuse the verified source files and skip copies already in the same asset store. With the default storage, participants load the audio from the experiment's own origin and the application bundle stays small. For a deployed experiment, include the Python package in its runtime environment as well.

For your own experiment, use `media_archive_url=MDT_V4_RELEASE` (imported from `musical_tests.prepare_media`) to use the GitHub pack. Calling `melodic_discrimination_test()` with no media arguments fetches the original clips from Gold-MSI. You can also supply your own archive URL with `examples/` and `item_bank/` at the ZIP root. The same manifest verifies every extracted clip. If you already serve the audio directly to participants, pass `media_dir` with that playback root. For an existing `static/mdt/` directory, this is `media_dir="/static/mdt"`. A cross-origin playback root must allow the experiment's origin in CORS.

## Use MDT in a battery

```python
from psynet.timeline import Timeline
from musical_tests.psynet_mdt import melodic_discrimination_test

timeline = Timeline(melodic_discrimination_test())
```

The default interim estimator is BM. The default final estimator is WL. Set `interim_estimator` and `final_estimator` independently to ML, BM, EAP or WL. Other arguments include `num_items`, `take_training`, `language`, `label` and `media_dir`. Use a unique label for each administration. The first draw uses the original first-item pool. Subsequent draws exclude previously heard melody families. Exact ties under the nearest-difficulty rule are sampled uniformly. A requested length must fit the available families.

Scored PsyNet trials retain the item ID, calibrated parameters, source melody, answer key, stimulus path, participant answer and binary score. The trial's `var.estimates` contains each `ability_METHOD` and `ability_METHOD_sem`. The participant variable named by the label (default `MDT`) contains the chosen final ability, SEM, estimator and actual length.

For the other three instruments, `MusicTrial.definition` also holds the original full bank row, selection ability, stimulus URL and required answer (if constrained). Each completed scored trial has the participant answer, binary score and all four estimates in `trial.var.estimates`. The participant variable named by the module label has the same final-score fields as MDT.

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
psynet test local
```

On a fresh machine, launch the MDT example once before running the bot test. Downloading the full bank can exceed the bot harness's 60-second startup timeout.

The reference data contain synthetic responses. Four complete adaptive histories cover all-correct, all-incorrect, mixed and alternating answers. At each step the tests check that the R-selected ID is among the Python candidates and compare the estimates and errors with catR 3.17. A separate fixture varies all four item parameters. To regenerate the fixtures from the repository root, run `Rscript tests/generate_reference.R` with catR 3.17 installed. Runtime scoring requires only NumPy and SciPy.

For the three newer ports, `tests/battery_reference.csv` covers 320 scoring steps across 12 full administrations, including the fixed CA-BAT first pair and constrained answer schedules. The independent R generator reads the pinned original source banks. Run the following from the repository root to reproduce the import, fixtures and bot check.

```sh
Rscript tests/export_instruments.R /path/to/mpt /path/to/cabat /path/to/piat
Rscript tests/generate_battery_reference.R /path/to/mpt /path/to/cabat /path/to/piat
python -m pytest tests
(cd examples/battery && psynet test local --n-bots 2 --parallel)
```

To exercise real playback, start the battery with `psynet debug local --isolated`. Set `PSYNET_AD_URL` to its participant link and `PSYNET_SOURCE` to the pinned PsyNet checkout with its Playwright dependencies and Chromium installed. Then run `node tests/battery_browser.cjs` from the package root. The walkthrough follows the English training and scoring flows, checks practice feedback, reloads a scored item in each test, and checks playback and response gating.

## Instruments and sources

When reporting results, cite the original instrument and record the port revision. The calibration banks and translations retain the original MIT notice in `musical_tests/data/LICENSE.md`.

| Instrument | Source used for the port | Research paper |
| --- | --- | --- |
| MDT | [mdt 2.9.2](https://github.com/pmcharrison/mdt/tree/bd99867) | [Harrison et al. (2017)](https://doi.org/10.1038/s41598-017-03586-z) |
| MPT | [mpt 0.15.2](https://github.com/pmcharrison/mpt/tree/fbd1f175765b6736e714466e8e9bf6f65fbbba7a) | [Larrouy-Maestri, Harrison & Müllensiefen (2019)](https://doi.org/10.3758/s13428-019-01225-1) |
| CA-BAT | [cabat 0.13.2](https://github.com/pmcharrison/cabat/tree/a50f8cc01af056908ec784f3e357dfe0642fc567) | [Harrison & Müllensiefen (2018)](https://doi.org/10.1038/s41598-018-30318-8) |
| PIAT | [piat 0.6.0](https://github.com/pmcharrison/piat/tree/fcfa4a220ff7247e741cd4711ebdb566845ad900) | [Gelding et al. (2020)](https://doi.org/10.1007/s00426-020-01322-3) |


The scoring reference is [psychTestRCAT 1.6.2](https://github.com/pmcharrison/psychTestRCAT/tree/a30ab2e37c044c7eee7982434a3837cc925f1702) with [catR 3.17](https://cran.r-project.org/package=catR).
