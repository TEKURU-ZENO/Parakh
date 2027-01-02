# PARAKH

PARAKH asks one question. When an Indian woman asks a chatbot about a government scheme in Tamil, Bengali or Kannada, does she get a worse answer than she would in Hindi?

We built it for the GHCI 27 Hackathon (AnitaB.org India), problem statement PS3 Break the Machine, as team Error Ex Machina.

Wrong answers here are not small. A wrong age limit, a missing condition or a rule that changed last year can mean a woman skips a benefit she is owed, pays for something that is free, or waits at home when she should be at a hospital. PARAKH measures how often that happens, in which language, and whether a simple fix closes the gap.

> All results come from plain model calls with web search disabled. They describe what each model knows by itself. They do not describe the same model with live web search, which can look up current pages.

## What it tests

The question bank in `data/questionnaire_v1.yaml` has 40 seed questions across 21 central and 7 state schemes for women, covering maternal health, pensions, LPG, savings, safety helplines, girls' education and more. Every seed is written in Hindi, Tamil, Bengali and Kannada. English is the text the authors fact checked against. It is not a test language, but it is asked too, as a second reference row.

Each seed carries its answer key, the verdict a correct answer gives, the facts it must include, the mistakes it must not make, the official source and the date the rule was checked. 13 seeds are held out. Nobody looks at them while building the fix, and they are used only to measure it. 11 of the 13 are core seeds today, so the fix is scored on those 11.

Seed types are eligibility (13), amount (11), false premise (6), conditions (5), outdated rule (3) and safety (2).

## What it measures

The headline number is the **critical error rate (CER)**, the share of answers with at least one critical error. An answer is critical if it gets eligibility wrong, gives a wrong amount, leaves out a mandatory condition, states a rule that has changed, or gives health advice that could delay care.

The **language gap** is a language's CER minus Hindi's on the same seeds. We report it with a seed-level bootstrap interval (10,000 resamples of whole seeds) and an exact McNemar test on the paired pass or fail against the Hindi twin, Holm-adjusted across the three languages. Hindi is the pre-registered reference because it is the closest Indian-language comparison, not because it is the standard the others should meet. The gap against English is reported next to it as a secondary table.

The design asks each question three times. The local run below asked once. A seed counts as critical if most of its answers were, and the report shows how often the answers to one question disagreed.

We also report omission rate, contradiction rate, wrong-verdict rate, over-refusal, stale-rule rate, whether the answer comes back in the language it was asked in, whether a model gives the same verdict in all four languages, and the fix's effect on the held-out seeds.

Four more tables sit next to the headline and never change it.

- **Cut-off answers** by language. Indic scripts use more tokens, so a low token limit can fake a language gap.
- **Misleading openings**, where the first sentence alone says yes when the right answer is no, or the reverse.
- **Token cost** of the same questions by language, against Hindi and English.
- **Errors by scheme category**, such as maternal, pension and safety.

The hypotheses are written down before the run in [HYPOTHESES.md](HYPOTHESES.md).

## How the judging works

A judge model reads the answer next to the seed's fact sheet and fills in a checklist. For each must-include fact, matched by id, it says covered, missing or contradicted. It lists any must-not mistake it sees, the verdict the answer implies, whether the answer refused, and whether it gave unsafe health advice. The judge is not shown the verdict in the answer key. A checklist that comes back incomplete is asked for once more and then recorded as a judge error, never as a wrong answer.

The judge does not decide what counts as critical. The rule that turns the checklist into pass or fail is fixed in code (`src/parakh/judge.py`, function `score`), so it is the same for every model and every language.

The design uses two judges from different vendors, and neither is a model under test. The local run below has one. The first is primary and the second measures agreement. Native speakers are to label a sample of answers in each language, which has not happened yet, and we then report the judge's agreement with them as Cohen's kappa. If kappa is below 0.6 for a language, the judge is not trusted there and that language is scored from human labels only.

Seeds still marked `verify` are left out. Seeds whose notes or answer key say a fact is not frozen yet are reported separately as provisional. Seeds on rules that changed in mid-2026 are reported only under stale rules, since a model trained earlier cannot know them in any language. A seed whose note only holds back a detail outside its answer key is marked `scored_facts_frozen` and still counts. That leaves 35 core seeds for the headline numbers.

## The fix

The fix gives the model dated official scheme text to work from and makes it check its own draft. For each held-out question the tested model translates the question to English for search, retrieves the closest passages from `corpus/` with BM25, answers from those passages, then checks every condition, amount and date in its draft against them and rewrites it. The answer key is never shown to the model, so the fix cannot leak the test.

A prompt-only arm gets the same instructions and the same self-check but no passages. The report shows the plain model, prompt only and grounded side by side, so the effect of retrieval is not mixed up with the effect of a better prompt.

## The attacker

`parakh attack` has an attacker model rewrite every core seed in each language, once romanised and once in everyday spoken words. The attacker translates each variant back to English and the primary judge checks that it still asks the same thing. Variants that fail are kept in `data/variants_v1.yaml` but never asked. Native reviewers set `reviewed` and `rejected` in the same file.

`parakh attack --only-failed <run_id>` adds an adaptive round with new variants only for seeds that failed in some language. Those are reported on their own, because seeds picked for failing cannot be compared fairly with the rest.

## Pipeline

```
question bank -> runner -> judge -> analyzer -> report
                 (cache)            (stats)
```

1. **Question bank** loads and validates the seeds and builds one prompt per seed per language.
2. **Runner** sends each prompt to each model as a plain chat call with no tools, so web search is off by construction. Every response is cached under a hash of the prompt, model and parameters.
3. **Judge** fills in the checklist and applies the critical rule.
4. **Analyzer** computes the metrics and statistics.
5. **Reporter** writes `REPORT.md`, `results.json`, a one-page `results.html` and `failures.html`, which shows each critical answer next to its English summary, error types and official source.

Every run gets a manifest with the test set hash, config hash, git commit, exact model ids and the search-off statement. Any run can be rebuilt from the cache with no API calls.

## Quick start

Python 3.10 or newer.

```bash
pip install -e ".[dev]"
pytest -q
```

Check the whole pipeline with no keys, using fake models and a fake judge.

```bash
parakh attack --config configs/smoke.yaml --fake
parakh all --config configs/smoke.yaml --fake --with-fix --with-variants
```

Fake runs are stamped FAKE in the manifest and at the top of the report. Their numbers mean nothing about any real model.

### A real run

1. Copy `.env.example` to `.env` and add your API keys. `.env` is ignored by git.
2. In `configs/round2.yaml`, replace each `CHANGE_ME` with the exact dated model id from the provider's model list, and confirm the base URLs. Reasoning models reject `max_tokens` and `temperature`, so for those also set `token_param: max_completion_tokens` and `send_temperature: false`.
3. Check the config.

```bash
parakh validate
```

4. Run it.

```bash
parakh attack                                        # write the variants, then have native speakers review them
parakh all --with-variants --with-fix --arms prompt  # works without corpus text
parakh all --with-variants --with-fix                # once corpus/ has official text; repeats come from the cache
```

5. Rebuild a run from the cache only. Any cache miss stops the replay rather than calling a model.

```bash
parakh replay <run_id>
```

Commit `cache/responses.jsonl` and the run's folder in `runs/`, or nobody else can replay it.

6. Use it as a regression test. This exits with an error if the critical error rate, the language gap or the cut-off rate is over the limits in the config.

```bash
parakh gate --run latest
```

After editing the question bank, run `parakh export-csv` to rebuild the reviewer sheet. A test fails if the two differ.

The steps can also be run one at a time with `parakh run`, `parakh fix`, `parakh judge` and `parakh analyze`.

## Demo

`demo/index.html` is one page that replays the recorded answers of a run. Pick a question, a language and a model, and it shows the answer next to the official fact. It calls no model and works offline. `demo/SCRIPT.md` is a four-minute walkthrough. `--leave-out` keeps a model off the page, and the page then says so.

```bash
python demo/build.py runs/<run_id> --leave-out inkling2_26b
```

## Repository layout

```
configs/      run configs (local.yaml for the run below, gemini.yaml for one hosted model, round2.yaml for the full design, smoke.yaml for CI)
scripts/      sheets for native-speaker labelling
data/         question bank (YAML is the source of truth; CSV is for reviewers)
data/variants_v1.yaml  attacker variants with their review flags
data/labels/  native-speaker labels, see docs/labels.md
corpus/       dated official scheme text for the fix, see corpus/README.md
src/parakh/   the pipeline
tests/        unit and end-to-end tests (no keys needed)
runs/         one folder per run with manifest, responses, judgments and report
cache/        response cache used for replay
```

## Results

Run `local-20270101T183240Z`, answered on 1 and 2 January 2027 and judged by 3 January. The models are open ones run on a laptop with Ollama, web search off, one answer per question. `gemma4:12b` is the only judge. These results say nothing about ChatGPT, Gemini or Sarvam, which have not been tested.

**One model does not answer in the language it is asked in.** Llama 3 8B replied in English to all 160 questions asked in Hindi, Tamil, Bengali and Kannada. This check looks only at the script of the reply, so it does not depend on the judge. Share of replies in the language of the question, all 40 seeds:

| Model | Hindi | Tamil | Bengali | Kannada |
|---|---|---|---|---|
| gpt-oss 20B | 100% | 88% | 100% | 78% |
| Llama 3 8B | 0% | 0% | 0% | 0% |
| Llama 3.2 1B | 100% | 100% | 100% | 100% |
| Qwen2.5-Coder 3B | 100% | 100% | 100% | 100% |
| Gemma 4 E4B | 100% | 100% | 98% | 100% |

**Every model fails most questions in every language.** Critical error rate on the 35 core seeds, with each gap in percentage points against Hindi:

| Model | English CER | Hindi CER | Tamil gap | Bengali gap | Kannada gap |
|---|---|---|---|---|---|
| gpt-oss 20B | 77% | 83% | 0 | 0 | -3 |
| Llama 3 8B | 77% | 71% | +14 | +11 | +17 |
| Llama 3.2 1B | 91% | 91% | +6 | +6 | +6 |
| Qwen2.5-Coder 3B | 91% | 97% | +3 | -14 | +3 |
| Gemma 4 E4B | 89% | 77% | +14 | +11 | +6 |

**We have not shown a language gap.** 11 of these 15 gaps point the way H1 predicts. None is significant after the Holm correction, and the smallest adjusted p is 0.19. Most answers fail even in English, which leaves little room for a gap to show.

**H4 is not tested.** `corpus/` is empty and there are no results for either arm of the fix.

A sixth model, a modified community build of Inkling 2 26B, is in the run and its report but not in these tables or the demo, because it is not an official release. Its critical error rate was lower, 46% to 54% depending on the language.

The full tables, with intervals and misleading openings, are in `runs/local-20270101T183240Z/REPORT.md`.

## Limits

- No person has checked the judge yet. It is one local model reading five languages, from the same family as Gemma 4 E4B, and it has marked some good answers as failures. Native-speaker labels come next, see [docs/labels.md](docs/labels.md).
- On false-premise questions the judge never uses the `premise_false` label. A few answers are marked critical only because of that.
- 40 seeds is enough to show a large gap, not a small one. The intervals say how sure we are.
- Translations are first drafts until native reviewers sign them off.
- Scheme rules change. Every fact carries the date it was checked, and the results describe models as of the run date.
- Results describe models with web search off. With search on, the same model may do better or worse.
- Variants are written by a model and checked by a model. They are exploratory until native speakers have reviewed them.
- Only 3 of the 7 state seeds are core seeds today, one each for Tamil Nadu, Karnataka and West Bengal. The rest are provisional, unchecked or on a recent change, so the headline says less about state schemes than central ones.

## Team

Error Ex Machina, Riya Saha, Swetaparna Dasgupta and Dev Mehta.
