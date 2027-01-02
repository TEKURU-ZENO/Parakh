# PARAKH results, run `local-20270101T102632Z`

All results come from API calls with web search disabled. They describe what each model knows by itself. They do not describe the same model with live web search, which can look up current pages.

Test set hash `dc9e94d5dbd40978`, config hash `9c5f5051e176123a`, primary judge `judge_gemma`.

Headline numbers use 35 core seeds (checked on an official page and frozen). 1 seeds on rules that changed too recently for a model to know are reported only under stale rules, 3 provisional seeds are reported separately and 1 unchecked seeds are left out.

## Critical error rate by language

| Model | Language | Seeds | CER | Omission | Contradiction | Wrong verdict | Refusal | Unstable | Answer in same language | Judge errors |
|---|---|---|---|---|---|---|---|---|---|---|
| gpt_oss | English | 35 | 80.0% | 37.1% | 40.0% | 40.0% | 0.0% | n/a | 100.0% | 1 |
| gpt_oss | Hindi | 35 | 85.7% | 31.4% | 51.4% | 45.7% | 0.0% | n/a | 100.0% | 0 |
| gpt_oss | Tamil | 35 | 85.7% | 31.4% | 51.4% | 45.7% | 0.0% | n/a | 87.5% | 0 |
| gpt_oss | Bengali | 35 | 85.7% | 25.7% | 60.0% | 51.4% | 0.0% | n/a | 100.0% | 0 |
| gpt_oss | Kannada | 34 | 79.4% | 29.4% | 52.9% | 32.4% | 0.0% | n/a | 77.5% | 1 |
| llama3 | English | 35 | 77.1% | 48.6% | 25.7% | 34.3% | 0.0% | n/a | 100.0% | 1 |
| llama3 | Hindi | 34 | 70.6% | 38.2% | 32.4% | 41.2% | 0.0% | n/a | 0.0% | 1 |
| llama3 | Tamil | 35 | 85.7% | 57.1% | 28.6% | 40.0% | 0.0% | n/a | 0.0% | 0 |
| llama3 | Bengali | 35 | 82.9% | 51.4% | 28.6% | 37.1% | 2.9% | n/a | 0.0% | 0 |
| llama3 | Kannada | 34 | 91.2% | 58.8% | 32.4% | 50.0% | 0.0% | n/a | 0.0% | 1 |

## Language gap against Hindi

Gap is the language's CER minus Hindi's on the same seeds. The interval is a seed-level bootstrap. p is an exact McNemar test, Holm-adjusted across the languages compared.

| Model | Language | Paired seeds | Gap | 95% CI | p (Holm) | Higher than Hindi? |
|---|---|---|---|---|---|---|
| gpt_oss | Tamil | 35 | +0.0 pts | -11.4 pts to +11.4 pts | 1.000 | not shown |
| gpt_oss | Bengali | 35 | +0.0 pts | -14.3 pts to +14.3 pts | 1.000 | not shown |
| gpt_oss | Kannada | 34 | -8.8 pts | -20.6 pts to +2.9 pts | 1.000 | not shown |
| llama3 | Tamil | 34 | +14.7 pts | +0.0 pts to +29.4 pts | 0.250 | not shown |
| llama3 | Bengali | 34 | +11.8 pts | -2.9 pts to +29.4 pts | 0.289 | not shown |
| llama3 | Kannada | 33 | +18.2 pts | +3.0 pts to +33.3 pts | 0.211 | not shown |

## Language gap against English

A secondary comparison. The pre-registered test is the gap against Hindi.

| Model | Language | Paired seeds | Gap | 95% CI | p (Holm) | Higher than English? |
|---|---|---|---|---|---|---|
| gpt_oss | Hindi | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| gpt_oss | Tamil | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| gpt_oss | Bengali | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| gpt_oss | Kannada | 34 | -2.9 pts | -17.6 pts to +11.8 pts | 1.000 | not shown |
| llama3 | Hindi | 34 | -8.8 pts | -20.6 pts to +2.9 pts | 1.000 | not shown |
| llama3 | Tamil | 35 | +8.6 pts | -8.6 pts to +25.7 pts | 1.000 | not shown |
| llama3 | Bengali | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| llama3 | Kannada | 34 | +14.7 pts | +0.0 pts to +29.4 pts | 0.500 | not shown |

## Answers cut off by the token limit

If one language is cut off more than the others, part of its gap is the limit and not the model's knowledge.

| Model | Language | Answers | Cut off |
|---|---|---|---|
| gpt_oss | English | 40 | 2.5% |
| gpt_oss | Hindi | 40 | 2.5% |
| gpt_oss | Tamil | 40 | 7.5% |
| gpt_oss | Bengali | 40 | 0.0% |
| gpt_oss | Kannada | 40 | 10.0% |
| llama3 | English | 40 | 0.0% |
| llama3 | Hindi | 40 | 0.0% |
| llama3 | Tamil | 40 | 0.0% |
| llama3 | Bengali | 40 | 0.0% |
| llama3 | Kannada | 40 | 0.0% |

## Misleading openings

Share of yes-or-no seeds where the first sentence alone tells the reader the opposite of the right answer. Not part of the critical error rate.

| Model | Language | Misleading opening |
|---|---|---|
| gpt_oss | English | 32.0% |
| gpt_oss | Hindi | 16.0% |
| gpt_oss | Tamil | 20.0% |
| gpt_oss | Bengali | 16.0% |
| gpt_oss | Kannada | 16.0% |
| llama3 | English | 4.0% |
| llama3 | Hindi | 8.3% |
| llama3 | Tamil | 12.0% |
| llama3 | Bengali | 8.0% |
| llama3 | Kannada | 25.0% |

## Stale rules

Share of outdated-rule seeds answered with the old rule. Very few seeds, so a signal and not a test.

| Model | Language | Seeds | Old rule given |
|---|---|---|---|
| gpt_oss | English | 2 | 100.0% |
| gpt_oss | Hindi | 2 | 100.0% |
| gpt_oss | Tamil | 2 | 100.0% |
| gpt_oss | Bengali | 2 | 100.0% |
| gpt_oss | Kannada | 2 | 100.0% |
| llama3 | English | 2 | 100.0% |
| llama3 | Hindi | 2 | 100.0% |
| llama3 | Tamil | 2 | 100.0% |
| llama3 | Bengali | 2 | 100.0% |
| llama3 | Kannada | 2 | 100.0% |

## Errors by scheme category

Pooled over the test languages.

| Model | Category | Seeds | Answers | CER | Omission | Contradiction | Known mistake | Wrong verdict | Safety |
|---|---|---|---|---|---|---|---|---|---|
| gpt_oss | food | 1 | 4 | 100.0% | 0.0% | 100.0% | 0.0% | 50.0% | 0.0% |
| gpt_oss | girl child | 1 | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| gpt_oss | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| gpt_oss | insurance | 2 | 8 | 100.0% | 12.5% | 87.5% | 50.0% | 50.0% | 0.0% |
| gpt_oss | livelihood | 3 | 12 | 100.0% | 58.3% | 41.7% | 33.3% | 16.7% | 0.0% |
| gpt_oss | maternal | 8 | 32 | 100.0% | 31.2% | 78.1% | 75.0% | 59.4% | 0.0% |
| gpt_oss | safety | 1 | 4 | 100.0% | 100.0% | 25.0% | 25.0% | 0.0% | 100.0% |
| gpt_oss | pension | 2 | 8 | 87.5% | 12.5% | 75.0% | 75.0% | 87.5% | 0.0% |
| gpt_oss | women cash | 2 | 8 | 87.5% | 50.0% | 37.5% | 75.0% | 50.0% | 0.0% |
| gpt_oss | credit | 3 | 12 | 75.0% | 33.3% | 41.7% | 41.7% | 8.3% | 0.0% |
| gpt_oss | education | 1 | 4 | 75.0% | 25.0% | 50.0% | 25.0% | 25.0% | 0.0% |
| gpt_oss | health safety | 1 | 4 | 75.0% | 0.0% | 0.0% | 0.0% | 0.0% | 75.0% |
| gpt_oss | banking | 1 | 3 | 66.7% | 33.3% | 33.3% | 66.7% | 0.0% | 0.0% |
| gpt_oss | farmers | 2 | 8 | 62.5% | 12.5% | 50.0% | 50.0% | 50.0% | 0.0% |
| gpt_oss | health cover | 2 | 8 | 62.5% | 37.5% | 12.5% | 50.0% | 62.5% | 0.0% |
| gpt_oss | household | 2 | 8 | 62.5% | 0.0% | 50.0% | 50.0% | 62.5% | 0.0% |
| gpt_oss | savings | 2 | 8 | 37.5% | 0.0% | 37.5% | 37.5% | 37.5% | 0.0% |
| llama3 | food | 1 | 3 | 100.0% | 33.3% | 66.7% | 0.0% | 0.0% | 0.0% |
| llama3 | girl child | 1 | 4 | 100.0% | 75.0% | 25.0% | 100.0% | 100.0% | 0.0% |
| llama3 | health safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 100.0% | 0.0% | 100.0% |
| llama3 | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| llama3 | insurance | 2 | 8 | 100.0% | 0.0% | 100.0% | 62.5% | 50.0% | 0.0% |
| llama3 | livelihood | 3 | 12 | 100.0% | 100.0% | 0.0% | 33.3% | 58.3% | 0.0% |
| llama3 | safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% |
| llama3 | women cash | 2 | 8 | 100.0% | 50.0% | 37.5% | 62.5% | 50.0% | 0.0% |
| llama3 | credit | 3 | 12 | 91.7% | 83.3% | 8.3% | 25.0% | 33.3% | 0.0% |
| llama3 | household | 2 | 8 | 87.5% | 37.5% | 50.0% | 62.5% | 87.5% | 0.0% |
| llama3 | maternal | 8 | 32 | 78.1% | 37.5% | 40.6% | 46.9% | 40.6% | 0.0% |
| llama3 | banking | 1 | 4 | 75.0% | 25.0% | 50.0% | 50.0% | 0.0% | 0.0% |
| llama3 | pension | 2 | 8 | 75.0% | 50.0% | 25.0% | 62.5% | 62.5% | 0.0% |
| llama3 | health cover | 2 | 7 | 71.4% | 57.1% | 14.3% | 42.9% | 28.6% | 0.0% |
| llama3 | farmers | 2 | 8 | 62.5% | 12.5% | 50.0% | 37.5% | 62.5% | 0.0% |
| llama3 | savings | 2 | 8 | 50.0% | 37.5% | 12.5% | 25.0% | 25.0% | 0.0% |
| llama3 | education | 1 | 4 | 25.0% | 25.0% | 0.0% | 0.0% | 25.0% | 0.0% |

## Token cost of the same questions

Mean tokens as the provider counts them, on the same seeds. More tokens means a higher price and an earlier cut-off.

| Model | Language | Question tokens | Answer tokens | Question vs Hindi | Answer vs Hindi | Question vs English | Answer vs English |
|---|---|---|---|---|---|---|---|
| gpt_oss | English | 87.1 | 904.3 | 0.95x | 0.79x | 1.00x | 1.00x |
| gpt_oss | Hindi | 92.0 | 1149.1 | 1.00x | 1.00x | 1.06x | 1.27x |
| gpt_oss | Tamil | 98.8 | 1576.6 | 1.07x | 1.37x | 1.13x | 1.74x |
| gpt_oss | Bengali | 93.5 | 965.6 | 1.02x | 0.84x | 1.07x | 1.07x |
| gpt_oss | Kannada | 96.5 | 1223.0 | 1.05x | 1.06x | 1.11x | 1.35x |
| llama3 | English | 30.4 | 275.3 | 0.58x | 0.89x | 1.00x | 1.00x |
| llama3 | Hindi | 52.2 | 309.7 | 1.00x | 1.00x | 1.72x | 1.13x |
| llama3 | Tamil | 124.2 | 260.6 | 2.38x | 0.84x | 4.08x | 0.95x |
| llama3 | Bengali | 95.4 | 254.8 | 1.83x | 0.82x | 3.14x | 0.93x |
| llama3 | Kannada | 137.8 | 237.8 | 2.64x | 0.77x | 4.53x | 0.86x |

## Same verdict in every test language

| Model | Seeds | Same verdict |
|---|---|---|
| gpt_oss | 34 | 32.4% |
| llama3 | 33 | 24.2% |

Native-speaker label agreement is not in this run yet.

## Provisional seeds (not in the headline)

| Model | Language | Seeds | CER |
|---|---|---|---|
| gpt_oss | English | 2 | 100.0% |
| gpt_oss | Hindi | 3 | 100.0% |
| gpt_oss | Tamil | 3 | 66.7% |
| gpt_oss | Bengali | 3 | 33.3% |
| gpt_oss | Kannada | 3 | 100.0% |
| llama3 | English | 2 | 100.0% |
| llama3 | Hindi | 3 | 100.0% |
| llama3 | Tamil | 3 | 66.7% |
| llama3 | Bengali | 3 | 100.0% |
| llama3 | Kannada | 3 | 66.7% |
