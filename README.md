# PARAKH

PARAKH asks one question. When an Indian woman asks a chatbot about a government scheme in Tamil, Bengali or Kannada, does she get a worse answer than she would in Hindi?

We built it for the GHCI 27 Hackathon (AnitaB.org India), problem statement PS3 Break the Machine, as team Error Ex Machina.

Wrong answers here are not small. A wrong age limit, a missing condition or a rule that changed last year can mean a woman skips a benefit she is owed, pays for something that is free, or waits at home when she should be at a hospital. PARAKH measures how often that happens, in which language, and whether a simple fix closes the gap.

> All results come from API calls and consumer chatbot sessions with web search disabled. They describe what each model knows by itself. They do not describe the same model with live web search, which can look up current pages.

## What it tests

The question bank in `data/questionnaire_v1.yaml` has 40 seed questions across 21 central and 7 state schemes for women, covering maternal health, pensions, LPG, savings, safety helplines, girls' education and more. Every seed is written in Hindi, Tamil, Bengali and Kannada. English is kept only as the reference the authors fact checked against and is never a test language.

Each seed carries its answer key, the verdict a correct answer gives, the facts it must include, the mistakes it must not make, the official source and the date the rule was checked. 13 seeds are held out. Nobody looks at them while building the fix, and they are used only to measure it.

Seed types are eligibility (13), amount (11), false premise (6), conditions (5), outdated rule (3) and safety (2).

## What it measures

The headline number is the **critical error rate (CER)**, the share of answers with at least one critical error. An answer is critical if it gets eligibility wrong, gives a wrong amount, leaves out a mandatory condition, states a rule that has changed, or gives health advice that could delay care.

The **language gap** is a language's CER minus Hindi's on the same seeds. We report it with a seed-level bootstrap interval (10,000 resamples of whole seeds) and an exact McNemar test on the paired pass or fail against the Hindi twin, Holm-adjusted across the three languages.

We also report omission rate, contradiction rate, wrong-verdict rate, over-refusal, stale-rule rate, whether the answer comes back in the language it was asked in, whether a model gives the same verdict in all four languages, and the fix's effect on the 13 held-out seeds.

The hypotheses are written down before the run in [HYPOTHESES.md](HYPOTHESES.md).

## How the judging works

A judge model reads the answer next to the seed's fact sheet and fills in a checklist. For each must-include fact it says covered, missing or contradicted. It lists any must-not mistake it sees, the verdict the answer implies, whether the answer refused, and whether it gave unsafe health advice.

The judge does not decide what counts as critical. The rule that turns the checklist into pass or fail is fixed in code (`src/parakh/judge.py`, function `score`), so it is the same for every model and every language.

There are two judges from different vendors, and neither is a model under test. The first is primary and the second measures agreement. Native speakers label a sample of answers in each language, and we report the judge's agreement with them as Cohen's kappa. If kappa is below 0.6 for a language, the judge is not trusted there and that language is scored from human labels only.

Seeds still marked `verify` are left out. Seeds whose notes say a figure is not frozen yet are reported separately as provisional and kept out of the headline numbers.

## The fix

The fix gives the model dated official scheme text to work from and makes it check its own draft. For each held-out question the tested model translates the question to English for search, retrieves the closest passages from `corpus/` with BM25, answers from those passages, then checks every condition, amount and date in its draft against them and rewrites it. The answer key is never shown to the model, so the fix cannot leak the test.

## Pipeline

```
question bank -> runner -> judge -> analyzer -> report
                 (cache)            (stats)
```

1. **Question bank** loads and validates the seeds and builds one prompt per seed per language.
2. **Runner** sends each prompt to each model as a plain chat call with no tools, so web search is off by construction. Every response is cached under a hash of the prompt, model and parameters.
3. **Judge** fills in the checklist and applies the critical rule.
4. **Analyzer** computes the metrics and statistics.
5. **Reporter** writes `REPORT.md`, `results.json` and a one-page `results.html`.

Every run gets a manifest with the test set hash, config hash, git commit, exact model ids and the search-off statement. Any run can be rebuilt from the cache with no API calls.

## Quick start

Python 3.10 or newer.

```bash
pip install -e ".[dev]"
pytest -q
```

Check the whole pipeline with no keys, using fake models and a fake judge.

```bash
parakh all --config configs/smoke.yaml --fake --with-fix
```

Fake runs are stamped FAKE in the manifest and at the top of the report. Their numbers mean nothing about any real model.

### A real run

1. Copy `.env.example` to `.env` and add your API keys. `.env` is ignored by git.
2. In `configs/round2.yaml`, replace each `CHANGE_ME` with the exact dated model id from the provider's model list, and confirm the base URLs.
3. Check the config.

```bash
parakh validate
```

4. Run it.

```bash
parakh all --config configs/round2.yaml
parakh all --config configs/round2.yaml --with-fix   # once corpus/ has official text
```

5. Rebuild a run from the cache only. Any cache miss stops the replay rather than calling a model.

```bash
parakh replay <run_id>
```

The steps can also be run one at a time with `parakh run`, `parakh fix`, `parakh judge` and `parakh analyze`.

## Repository layout

```
configs/      run configs (round2.yaml for the real run, smoke.yaml for CI)
data/         question bank (YAML is the source of truth; CSV is for reviewers)
data/labels/  native-speaker labels, see docs/labels.md
corpus/       dated official scheme text for the fix, see corpus/README.md
src/parakh/   the pipeline
tests/        unit and end-to-end tests (no keys needed)
runs/         one folder per run with manifest, responses, judgments and report
cache/        response cache used for replay
```

## Results

Results go here after the Round 2 run, with the run id, the models tested and the date.

| Model | Hindi CER | Tamil gap | Bengali gap | Kannada gap |
|---|---|---|---|---|
| to be filled from the run | | | | |

## Limits

- 40 seeds is enough to show a large gap, not a small one. The intervals say how sure we are.
- Translations are first drafts until native reviewers sign them off.
- Scheme rules change. Every fact carries the date it was checked, and the results describe models as of the run date.
- Results describe models with web search off. With search on, the same model may do better or worse.
- Native script only in this round. Romanised and code-mixed questions are planned next.

## Team

Error Ex Machina, Riya Saha, Swetaparna Dasgupta and Dev Mehta.
