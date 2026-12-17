# PsyNet musical ability tests

> [!WARNING]
> **Work in progress.** The ports and their interfaces are still being validated. Check the participant experience, scoring and exported data in your own pilot before collecting study data.

This package provides four reusable PsyNet timeline modules. Each uses its original calibrated item bank, instructions, worked examples and repeatable practice with feedback. The default language is English.

**LLM use.** OpenAI Codex, using GPT‑6, GPT‑6.2 Astra and GPT‑6.2 Sol, assisted with implementation and testing.

| Instrument | Bank | Default scored trials | Participant task |
| --- | ---: | ---: | --- |
| Melodic Discrimination Test (MDT) | 1,920 | 20 | Pick the odd melody out of three. |
| Mistuning Perception Test (MPT) | 2,280 | 30 | Pick the clip with the out-of-tune vocal. |
| Computerised Adaptive Beat Alignment Test (CA-BAT) | 10,000 | 25 | Pick the clip with the beeps on the beat. |
| Pitch Imagery Arrow Task (PIAT) | 3,600 | 25 | Follow the arrows and judge whether the probe matches the imagined pitch. |

## Try an example

Install [PsyNet's workstation prerequisites](https://psynetdev.gitlab.io/PsyNet/install.html), then run the following from the repository root. Set `example=mdt` to try the Melodic Discrimination Test or `example=battery` to run MPT, CA-BAT and PIAT in sequence.

```sh
example=mdt
cd "examples/$example"
uv venv --python 3.12
source .venv/bin/activate
uv pip install psynet
psynet setup
psynet debug local --isolated
```

Open the participant link printed after `Ready.` The battery streams its clips from Gold-MSI. **MDT's first launch downloads 1.09 GiB of audio** and shows how many of the missing clips it has verified. Allow several minutes on a new machine. Later launches reuse the cache.

After a test run, see [Scoring and exports](#scoring-and-exports) to find each participant's ability estimate and standard error.

### Deploy an example

Run the [standard PsyNet deployment commands](https://psynetdev.gitlab.io/PsyNet/deploy/running_a_study.html) from the example directory after setup. Use `psynet debug local --docker` to check the deployment image locally. Both the local environment and the image install the same GitHub revision of the library and the dependencies pinned in `constraints.txt`.

## Run MPT, CA-BAT and PIAT

The [battery example](examples/battery/experiment.py) shows the three modules together.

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

All three accept `num_items`, `take_training`, `label`, `language`, `media_dir`, `interim_estimator` and `final_estimator`. Give each module instance a unique label. During scored trials the default interim estimator is BM and the final estimator is WL. ML, BM, EAP and WL can each be used at either stage. Selection uses the original nearest-difficulty rule (`bOpt`) with uniform draws among tied eligible items. These modules implement the standard-normal prior used by the published configurations.

- **MPT** uses difficulty including the song effects and presents each song at most once. Set `constrain_answers=True` to draw the required answer position independently for each trial before the test starts. Languages are `de`, `en`, `fr`, `da`, `ru`, `nl`, `it`, `es`, `de_f`, `lv` and `pt`.
- **CA-BAT** uses the bank difficulty excluding track effects and presents each track at most once. It also accepts `constrain_answers=True`. Set `fix_first_item=True` to restrict the first draw to the original pair of items 23 and 24. Both options default to false. Its default result label is `BAT`. Languages are `de`, `en`, `fr`, `ru`, `es`, `nl`, `it`, `lv` and `pt`.
- **PIAT** independently draws the required match/no-match key for each trial with replacement and excludes items already used in the current administration. The module visit stores the plan as `correct_answers`. Scored answers use `"1"` for Match and `"0"` for No match. Languages are `en`, `de`, `tr`, `it` and `lv`.

MPT and CA-BAT lengths must fit the available songs or tracks. PIAT accepts up to 1,800 trials, the number of unique items available for either answer key. This ensures even an all-match or all-no-match schedule can run to completion. Each scored trial stores the required key and the key of the selected item.

The default media roots are the original Gold-MSI hosts. The browser attempts playback when a trial starts and provides a play button if a browser gesture is required. Answers open after the clip finishes. For a local or institutional mirror, pass its root URL as `media_dir` and retain the following paths.

| Instrument | Training | Scored items |
| --- | --- | --- |
| MPT | `training/*.mp3` | `v1-1/audio/*.mp3` |
| CA-BAT | `practice-items/*.mp3` | `audio/*.mp3` |
| PIAT | MP4s at the root | MP4s at the root |

## Run the MDT example locally

Choose `example=mdt` in the [quickstart](#try-an-example).

PsyNet prepares the audio as part of launch. The example downloads missing clips from Gold-MSI over HTTPS and verifies all 1,923 recordings against the bundled SHA-256 manifest. The 1.09 GiB source cache lives at `~/.cache/musical-tests/mdt-v4` on the machine launching the experiment. Set `MDT_MEDIA_CACHE` to use another directory outside the experiment.

PsyNet registers the MP3s as managed assets. Later launches reuse the verified source files and skip copies already in the same asset store. With the default storage, participants load the audio from the experiment's own origin and the application bundle stays small.

To use the [MDT v4 GitHub ZIP](https://github.com/cms-cambridge/psynet-musical-ability-tests/releases/tag/mdt-media-v4), launch with `MDT_USE_GITHUB_RELEASE=1 psynet debug local --isolated`. Both sources use the same verified cache. If you use an archive from a private GitHub repository, authenticate GitHub CLI on the machine launching the experiment.

For your own experiment, pass `media_archive_url=MDT_V4_RELEASE` (imported from `musical_tests.prepare_media`) to select the GitHub pack. You can also pass a ZIP URL with `examples/` and `item_bank/` at the archive root. The same manifest verifies every extracted clip. To serve audio directly to participants from another host, pass its playback root as `media_dir`. For files under `static/mdt/`, use `media_dir="/static/mdt"`. A cross-origin playback root must allow the experiment's origin in CORS.

## Use MDT in a battery

```python
from psynet.timeline import Timeline
from musical_tests.psynet_mdt import melodic_discrimination_test

timeline = Timeline(melodic_discrimination_test())
```

The default interim estimator is BM. The default final estimator is WL. Set `interim_estimator` and `final_estimator` independently to ML, BM, EAP or WL. Other arguments include `num_items`, `take_training`, `label` and `media_dir`. Give each module instance a unique label. The first draw uses the original first-item pool. Subsequent draws exclude melody families heard in the current administration. Exact ties under the nearest-difficulty rule are sampled uniformly. A requested length must fit the available families.

### Plan MDT timing

PsyNet estimates **9 minutes 30 seconds** for the default 20 questions and one pass through training. Before item selection, it budgets 23 seconds per question using the bank's mean recording length. Each scored question credits the selected recording's duration rounded up to the next whole second, plus **3 seconds for the response**. Shorter and longer runs therefore earn different time credit. Participants can repeat practice as often as they like, but only the first pass earns credit. Pilot the response allowance before setting study duration and compensation.

If you wrap the module in another PsyNet `while_loop`, set `fix_time_credit=False` on that outer loop to preserve the variable credit for scored questions.

The answer buttons unlock when playback finishes. The recordings last 11–37 seconds, so actual time varies with the items selected and any repeated practice. The [manifest](musical_tests/data/mdt-media.csv) includes the duration of each original MP3, measured with `ffprobe`. If you change the host, serve the same recordings.

### Run MDT in another language

Set `locale` in [the example's config.txt](examples/mdt/config.txt) to `de`, `es`, `fr`, `it`, `lv`, `pt` or `ru`, then launch as usual. PsyNet uses one locale per deployment. MDT uses the deployed locale when it has a translation and falls back to English otherwise. When embedding MDT in another experiment, `melodic_discrimination_test(language="de_f")` selects the original formal German text while PsyNet's controls follow the deployment locale. The optional `language` argument also accepts any of the standard MDT locales, including `en`.

MDT ships its original translations as [PsyNet gettext catalogs](musical_tests/locales). The example's own catalogs translate its title. Edit the corresponding package `.po` file to revise the test text. To refresh the package template after changing the English text, run this from the repository root with the MDT environment active and GNU gettext installed.

```sh
python -c 'from psynet.translation.utils import create_pot; create_pot("musical_tests/psynet_mdt.py", "musical_tests/locales/musical_tests.pot")'
```

## Scoring and exports

For all four tests, **use `database/module_state.csv` for one final score per administration**. After `psynet export local`, look in the export's `database/` directory. Each CSV corresponds to the database table of the same name. PsyNet's Python API uses `.var` (singular). The database and CSVs store these variables as JSON in the `vars` column.

| What you need | Export file | Where to look |
| --- | --- | --- |
| Final ability for each administration | `module_state.csv` | Read `result` inside `vars`. Use `participant_id`, `module_id` and `run_index` to distinguish visits. |
| Latest completed result for each test | `participant.csv` | Read the module label inside `vars`, e.g. `MDT` for `participant.var.MDT`. |
| Ability estimates after each scored item | `trial.csv` | Read `estimates` inside `vars`, e.g. `ability_WL` and `ability_WL_sem`. |
| Response and item correctness | `trial.csv` | The `answer` column holds the response. The `score` column is 1 for correct and 0 for incorrect. |

The default labels are `MDT`, `MPT`, `BAT` (CA-BAT) and `PIAT`. A custom `label` changes both the `module_id` and the key in the participant's `vars`. If a participant takes MDT twice, the module table keeps both results with `run_index` 1 and 2. The participant's `MDT` entry updates on the last scored answer, even if they leave the final screen open and the module's `finished` flag is still false.

### Read final scores in Python

Run this from the export directory. The test saves `result` after the last scored item. The example skips visits without an ability estimate and prints the score, its standard error, the final estimator (WL by default) and the number of scored items.

```python
import csv
import json

with open("database/module_state.csv", encoding="utf-8", newline="") as file:
    for visit in csv.DictReader(file):
        result = json.loads(visit["vars"]).get("result")
        if not isinstance(result, dict) or "ability" not in result:
            continue
        print(
            visit["participant_id"], visit["module_id"], visit["run_index"],
            result["ability"], result["ability_sem"],
            result["estimator"], result["num_items"],
        )
```

### Link scores to individual items

Join `trial.module_state_id` to `module_state.id` and `module_state.participant_id` to `participant.id`. Within a visit, use `num` in the trial's `definition` JSON for the item order. Each trial's `estimates` contains the cumulative ML, BM, EAP and WL estimates and their standard errors. See [EAP uncertainty](#score-existing-responses) for the distinction between `ability_EAP_sem` and `ability_EAP_posterior_sd`.

All four tests store the bank row, stimulus URL and `selection_theta` (the ability used to choose the item) in the trial definition. MDT uses `oddity` for the correct position and `duration_seconds` for the recording length. In the definition JSON, `in_key` is a boolean, counts are numbers and missing `length_crotchets` values are `null`. Older MDT exports used strings. Compare those values explicitly with `"TRUE"` and treat `"NA"` as missing. Python treats both `"FALSE"` and `"TRUE"` as truthy.

For MPT, CA-BAT and PIAT, the definition also includes the required answer if constrained. Read constrained answer plans from `correct_answers` in the module visit's `vars`. Older exports stored them under `<label>_correct_answers` in the participant's `vars`.

## Score existing responses

```python
from musical_tests.scoring import estimate_all

items = [[1.31, -0.2, 1/3, 1], [1.31, 0.4, 1/3, 1]]
estimates = estimate_all(items, [1, 0])
```

Each row contains discrimination, difficulty, lower asymptote and upper asymptote. The historical bank calls the last column `inattention`; its values are upper asymptotes. Scoring uses the logistic metric, a standard normal prior, catR's default ability bounds of −4 and +4, and 33-point trapezoidal quadrature for EAP.

**EAP uncertainty.** The historical psychTestRCAT exporter calls `semTheta` without passing the response vector. For compatibility, `ability_EAP_sem` reproduces that result. For posterior uncertainty given the responses, use `ability_EAP_posterior_sd`. For the other estimators the exported SEM is catR's classic SEM.

## Verify

For code changes, start with the [contributor and agent instructions](AGENTS.md). They link to the PsyNet skills for the version used here. When updating the version of the library used by the examples, pin both examples to the same Git commit in `requirements.txt` and regenerate their lockfiles with `psynet generate-constraints`. Run these checks from the repository root with the example's environment active.

```sh
python -m pytest tests
(cd examples/mdt && psynet test local)
```

On a fresh machine, launch the MDT example once before running the bot test. Downloading the full bank can exceed the bot harness's 60-second startup timeout.

The default serial MDT test runs three bots with alternating, all-correct and all-incorrect answers. It checks each question's credit and the final total. The all-correct bot also repeats practice to check that the extra pass earns no credit.

Four synthetic reference histories cover all-correct, all-incorrect, mixed and alternating answers. At each step the tests compare the complete set of nearest eligible IDs, the selected item's key and filename, and its cumulative estimates and errors against the original R bank and catR 3.17. A separate fixture varies all four item parameters. Runtime scoring requires only NumPy and SciPy.

To regenerate these fixtures, use the [MDT 2.9.2 checkout](https://github.com/pmcharrison/mdt/tree/bd99867). To independently check a PsyNet export, pass the directory containing `trial.csv` to the second command. It uses `jsonlite` and catR 3.17 to verify each non-failed, scored visit labelled `MDT`, including trial scores, cumulative estimates, final results and each participant's latest result. The third command tests the checker itself using valid and deliberately corrupted exports.

```sh
Rscript tests/generate_reference.R /path/to/mdt
Rscript tests/check_mdt_export.R /path/to/export/database /path/to/mdt
MDT_R_ROOT=/path/to/mdt python -m pytest tests/test_mdt_export.py
```

Very small numerical differences between R and SciPy can change the next item when the estimate is almost exactly halfway between two difficulties. We observed this once with MPT using ML for interim selection.

For the three newer ports, `tests/battery_reference.csv` covers 320 scoring steps across 12 full administrations, including the fixed CA-BAT first pair and constrained answer schedules. The independent R generator reads the pinned original source banks. Run the following from the repository root to reproduce the import, fixtures and bot check.

```sh
Rscript tests/export_instruments.R /path/to/mpt /path/to/cabat /path/to/piat
Rscript tests/generate_battery_reference.R /path/to/mpt /path/to/cabat /path/to/piat
python -m pytest tests
(cd examples/battery && psynet test local --n-bots 2 --parallel)
```

To exercise real playback, start the battery with `psynet debug local --isolated`. Set `PSYNET_AD_URL` to its participant link and `PSYNET_SOURCE` to the pinned PsyNet checkout with its Playwright dependencies and Chromium installed. Then run `node tests/battery_browser.cjs` from the package root. The walkthrough follows the English training and scoring flows, checks practice feedback, reloads a scored item in each test, and checks playback and response gating.

## Instruments and sources

When reporting results, cite the original instrument and record the port revision. The Python code is available under the [MIT licence](LICENSE). The calibration banks and translations retain their [original MIT notice](musical_tests/data/LICENSE.md).

| Instrument | Source used for the port | Research paper |
| --- | --- | --- |
| MDT | [mdt 2.9.2](https://github.com/pmcharrison/mdt/tree/bd99867) | [Harrison et al. (2017)](https://doi.org/10.1038/s41598-017-03586-z) |
| MPT | [mpt 0.15.2](https://github.com/pmcharrison/mpt/tree/fbd1f175765b6736e714466e8e9bf6f65fbbba7a) | [Larrouy-Maestri, Harrison & Müllensiefen (2019)](https://doi.org/10.3758/s13428-019-01225-1) |
| CA-BAT | [cabat 0.13.2](https://github.com/pmcharrison/cabat/tree/a50f8cc01af056908ec784f3e357dfe0642fc567) | [Harrison & Müllensiefen (2018)](https://doi.org/10.1038/s41598-018-30318-8) |
| PIAT | [piat 0.6.0](https://github.com/pmcharrison/piat/tree/fcfa4a220ff7247e741cd4711ebdb566845ad900) | [Gelding et al. (2020)](https://doi.org/10.1007/s00426-020-01322-3) |


The scoring reference is [psychTestRCAT 1.6.2](https://github.com/pmcharrison/psychTestRCAT/tree/a30ab2e37c044c7eee7982434a3837cc925f1702) with [catR 3.17](https://cran.r-project.org/package=catR).
