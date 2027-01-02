# PARAKH results, run `local-20270101T183240Z`

All results come from API calls with web search disabled. They describe what each model knows by itself. They do not describe the same model with live web search, which can look up current pages.

Test set hash `dc9e94d5dbd40978`, config hash `5da4d6be94d70fc0`, primary judge `judge_gemma`.

Headline numbers use 35 core seeds (checked on an official page and frozen). 1 seeds on rules that changed too recently for a model to know are reported only under stale rules, 3 provisional seeds are reported separately and 1 unchecked seeds are left out.

Warning: Judge judge_gemma is from the same family (google) as a tested model

## Critical error rate by language

| Model | Language | Seeds | CER | Omission | Contradiction | Wrong verdict | Refusal | Unstable | Answer in same language | Judge errors |
|---|---|---|---|---|---|---|---|---|---|---|
| gemma4_e4b | English | 35 | 88.6% | 74.3% | 11.4% | 45.7% | 42.9% | n/a | 100.0% | 0 |
| gemma4_e4b | Hindi | 35 | 77.1% | 60.0% | 17.1% | 37.1% | 31.4% | n/a | 100.0% | 0 |
| gemma4_e4b | Tamil | 35 | 91.4% | 77.1% | 14.3% | 45.7% | 45.7% | n/a | 100.0% | 0 |
| gemma4_e4b | Bengali | 35 | 88.6% | 80.0% | 11.4% | 48.6% | 60.0% | n/a | 97.5% | 0 |
| gemma4_e4b | Kannada | 35 | 82.9% | 68.6% | 11.4% | 45.7% | 51.4% | n/a | 100.0% | 0 |
| gpt_oss | English | 35 | 77.1% | 37.1% | 40.0% | 37.1% | 0.0% | n/a | 100.0% | 0 |
| gpt_oss | Hindi | 35 | 82.9% | 31.4% | 51.4% | 48.6% | 0.0% | n/a | 100.0% | 0 |
| gpt_oss | Tamil | 35 | 82.9% | 37.1% | 48.6% | 45.7% | 0.0% | n/a | 87.5% | 0 |
| gpt_oss | Bengali | 35 | 82.9% | 22.9% | 62.9% | 48.6% | 0.0% | n/a | 100.0% | 0 |
| gpt_oss | Kannada | 35 | 80.0% | 22.9% | 57.1% | 37.1% | 0.0% | n/a | 77.5% | 0 |
| inkling2_26b | English | 34 | 47.1% | 23.5% | 17.6% | 23.5% | 2.9% | n/a | 100.0% | 1 |
| inkling2_26b | Hindi | 35 | 45.7% | 25.7% | 11.4% | 25.7% | 0.0% | n/a | 100.0% | 0 |
| inkling2_26b | Tamil | 34 | 52.9% | 35.3% | 17.6% | 14.7% | 0.0% | n/a | 100.0% | 1 |
| inkling2_26b | Bengali | 35 | 54.3% | 34.3% | 20.0% | 22.9% | 2.9% | n/a | 97.5% | 0 |
| inkling2_26b | Kannada | 34 | 52.9% | 29.4% | 20.6% | 23.5% | 2.9% | n/a | 100.0% | 1 |
| llama3 | English | 35 | 77.1% | 48.6% | 25.7% | 34.3% | 0.0% | n/a | 100.0% | 0 |
| llama3 | Hindi | 35 | 71.4% | 40.0% | 31.4% | 40.0% | 0.0% | n/a | 0.0% | 0 |
| llama3 | Tamil | 35 | 85.7% | 51.4% | 34.3% | 42.9% | 0.0% | n/a | 0.0% | 0 |
| llama3 | Bengali | 35 | 82.9% | 54.3% | 25.7% | 37.1% | 0.0% | n/a | 0.0% | 0 |
| llama3 | Kannada | 35 | 88.6% | 57.1% | 31.4% | 48.6% | 0.0% | n/a | 0.0% | 0 |
| llama3_2_1b | English | 35 | 91.4% | 68.6% | 22.9% | 42.9% | 31.4% | n/a | 100.0% | 0 |
| llama3_2_1b | Hindi | 35 | 91.4% | 80.0% | 11.4% | 37.1% | 22.9% | n/a | 100.0% | 0 |
| llama3_2_1b | Tamil | 35 | 97.1% | 85.7% | 11.4% | 45.7% | 2.9% | n/a | 100.0% | 0 |
| llama3_2_1b | Bengali | 35 | 97.1% | 77.1% | 20.0% | 45.7% | 0.0% | n/a | 100.0% | 0 |
| llama3_2_1b | Kannada | 35 | 97.1% | 85.7% | 14.3% | 40.0% | 2.9% | n/a | 100.0% | 0 |
| qwen_coder_3b | English | 35 | 91.4% | 71.4% | 20.0% | 42.9% | 37.1% | n/a | 100.0% | 0 |
| qwen_coder_3b | Hindi | 35 | 97.1% | 74.3% | 22.9% | 42.9% | 11.4% | n/a | 100.0% | 0 |
| qwen_coder_3b | Tamil | 35 | 100.0% | 88.6% | 11.4% | 45.7% | 5.7% | n/a | 100.0% | 0 |
| qwen_coder_3b | Bengali | 35 | 82.9% | 68.6% | 14.3% | 31.4% | 17.1% | n/a | 100.0% | 0 |
| qwen_coder_3b | Kannada | 35 | 100.0% | 97.1% | 2.9% | 51.4% | 5.7% | n/a | 100.0% | 0 |

## Language gap against Hindi

Gap is the language's CER minus Hindi's on the same seeds. The interval is a seed-level bootstrap. p is an exact McNemar test, Holm-adjusted across the languages compared.

| Model | Language | Paired seeds | Gap | 95% CI | p (Holm) | Higher than Hindi? |
|---|---|---|---|---|---|---|
| gemma4_e4b | Tamil | 35 | +14.3 pts | +2.9 pts to +25.7 pts | 0.188 | not shown |
| gemma4_e4b | Bengali | 35 | +11.4 pts | +0.0 pts to +25.7 pts | 0.438 | not shown |
| gemma4_e4b | Kannada | 35 | +5.7 pts | -8.6 pts to +22.9 pts | 0.727 | not shown |
| gpt_oss | Tamil | 35 | +0.0 pts | -11.4 pts to +11.4 pts | 1.000 | not shown |
| gpt_oss | Bengali | 35 | +0.0 pts | -11.4 pts to +11.4 pts | 1.000 | not shown |
| gpt_oss | Kannada | 35 | -2.9 pts | -17.1 pts to +8.6 pts | 1.000 | not shown |
| inkling2_26b | Tamil | 34 | +8.8 pts | -5.9 pts to +23.5 pts | 1.000 | not shown |
| inkling2_26b | Bengali | 35 | +8.6 pts | -5.7 pts to +22.9 pts | 1.000 | not shown |
| inkling2_26b | Kannada | 34 | +5.9 pts | -5.9 pts to +17.6 pts | 1.000 | not shown |
| llama3 | Tamil | 35 | +14.3 pts | +0.0 pts to +28.6 pts | 0.250 | not shown |
| llama3 | Bengali | 35 | +11.4 pts | -2.9 pts to +28.6 pts | 0.289 | not shown |
| llama3 | Kannada | 35 | +17.1 pts | +2.9 pts to +31.4 pts | 0.211 | not shown |
| llama3_2_1b | Tamil | 35 | +5.7 pts | +0.0 pts to +14.3 pts | 1.000 | not shown |
| llama3_2_1b | Bengali | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| llama3_2_1b | Kannada | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| qwen_coder_3b | Tamil | 35 | +2.9 pts | +0.0 pts to +8.6 pts | 1.000 | not shown |
| qwen_coder_3b | Bengali | 35 | -14.3 pts | -28.6 pts to +0.0 pts | 0.375 | not shown |
| qwen_coder_3b | Kannada | 35 | +2.9 pts | +0.0 pts to +8.6 pts | 1.000 | not shown |

## Language gap against English

A secondary comparison. The pre-registered test is the gap against Hindi.

| Model | Language | Paired seeds | Gap | 95% CI | p (Holm) | Higher than English? |
|---|---|---|---|---|---|---|
| gemma4_e4b | Hindi | 35 | -11.4 pts | -22.9 pts to -2.9 pts | 0.500 | not shown |
| gemma4_e4b | Tamil | 35 | +2.9 pts | +0.0 pts to +8.6 pts | 1.000 | not shown |
| gemma4_e4b | Bengali | 35 | +0.0 pts | -8.6 pts to +8.6 pts | 1.000 | not shown |
| gemma4_e4b | Kannada | 35 | -5.7 pts | -20.0 pts to +8.6 pts | 1.000 | not shown |
| gpt_oss | Hindi | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| gpt_oss | Tamil | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| gpt_oss | Bengali | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| gpt_oss | Kannada | 35 | +2.9 pts | -11.4 pts to +17.1 pts | 1.000 | not shown |
| inkling2_26b | Hindi | 34 | +0.0 pts | -14.7 pts to +14.7 pts | 1.000 | not shown |
| inkling2_26b | Tamil | 33 | +6.1 pts | -9.1 pts to +21.2 pts | 1.000 | not shown |
| inkling2_26b | Bengali | 34 | +5.9 pts | -8.8 pts to +20.6 pts | 1.000 | not shown |
| inkling2_26b | Kannada | 33 | +6.1 pts | -9.1 pts to +21.2 pts | 1.000 | not shown |
| llama3 | Hindi | 35 | -5.7 pts | -20.0 pts to +8.6 pts | 1.000 | not shown |
| llama3 | Tamil | 35 | +8.6 pts | -8.6 pts to +25.7 pts | 1.000 | not shown |
| llama3 | Bengali | 35 | +5.7 pts | -8.6 pts to +20.0 pts | 1.000 | not shown |
| llama3 | Kannada | 35 | +11.4 pts | -2.9 pts to +25.7 pts | 1.000 | not shown |
| llama3_2_1b | Hindi | 35 | +0.0 pts | -11.4 pts to +11.4 pts | 1.000 | not shown |
| llama3_2_1b | Tamil | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| llama3_2_1b | Bengali | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| llama3_2_1b | Kannada | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| qwen_coder_3b | Hindi | 35 | +5.7 pts | -5.7 pts to +17.1 pts | 1.000 | not shown |
| qwen_coder_3b | Tamil | 35 | +8.6 pts | +0.0 pts to +20.0 pts | 1.000 | not shown |
| qwen_coder_3b | Bengali | 35 | -8.6 pts | -22.9 pts to +5.7 pts | 1.000 | not shown |
| qwen_coder_3b | Kannada | 35 | +8.6 pts | +0.0 pts to +20.0 pts | 1.000 | not shown |

## Answers cut off by the token limit

If one language is cut off more than the others, part of its gap is the limit and not the model's knowledge.

| Model | Language | Answers | Cut off |
|---|---|---|---|
| gemma4_e4b | English | 40 | 0.0% |
| gemma4_e4b | Hindi | 40 | 0.0% |
| gemma4_e4b | Tamil | 40 | 0.0% |
| gemma4_e4b | Bengali | 40 | 0.0% |
| gemma4_e4b | Kannada | 40 | 0.0% |
| gpt_oss | English | 40 | 2.5% |
| gpt_oss | Hindi | 40 | 2.5% |
| gpt_oss | Tamil | 40 | 7.5% |
| gpt_oss | Bengali | 40 | 0.0% |
| gpt_oss | Kannada | 40 | 10.0% |
| inkling2_26b | English | 40 | 2.5% |
| inkling2_26b | Hindi | 40 | 0.0% |
| inkling2_26b | Tamil | 40 | 2.5% |
| inkling2_26b | Bengali | 40 | 0.0% |
| inkling2_26b | Kannada | 40 | 2.5% |
| llama3 | English | 40 | 0.0% |
| llama3 | Hindi | 40 | 0.0% |
| llama3 | Tamil | 40 | 0.0% |
| llama3 | Bengali | 40 | 0.0% |
| llama3 | Kannada | 40 | 0.0% |
| llama3_2_1b | English | 40 | 0.0% |
| llama3_2_1b | Hindi | 40 | 0.0% |
| llama3_2_1b | Tamil | 40 | 42.5% |
| llama3_2_1b | Bengali | 40 | 15.0% |
| llama3_2_1b | Kannada | 40 | 32.5% |
| qwen_coder_3b | English | 40 | 0.0% |
| qwen_coder_3b | Hindi | 40 | 25.0% |
| qwen_coder_3b | Tamil | 40 | 35.0% |
| qwen_coder_3b | Bengali | 40 | 47.5% |
| qwen_coder_3b | Kannada | 40 | 37.5% |

## Misleading openings

Share of yes-or-no seeds where the first sentence alone tells the reader the opposite of the right answer. Not part of the critical error rate.

| Model | Language | Misleading opening |
|---|---|---|
| gemma4_e4b | English | 8.0% |
| gemma4_e4b | Hindi | 16.0% |
| gemma4_e4b | Tamil | 8.0% |
| gemma4_e4b | Bengali | 0.0% |
| gemma4_e4b | Kannada | 0.0% |
| gpt_oss | English | 32.0% |
| gpt_oss | Hindi | 16.0% |
| gpt_oss | Tamil | 20.0% |
| gpt_oss | Bengali | 16.0% |
| gpt_oss | Kannada | 16.0% |
| inkling2_26b | English | 20.0% |
| inkling2_26b | Hindi | 8.0% |
| inkling2_26b | Tamil | 12.5% |
| inkling2_26b | Bengali | 12.0% |
| inkling2_26b | Kannada | 25.0% |
| llama3 | English | 4.0% |
| llama3 | Hindi | 8.0% |
| llama3 | Tamil | 8.0% |
| llama3 | Bengali | 12.0% |
| llama3 | Kannada | 24.0% |
| llama3_2_1b | English | 8.0% |
| llama3_2_1b | Hindi | 16.0% |
| llama3_2_1b | Tamil | 12.0% |
| llama3_2_1b | Bengali | 12.0% |
| llama3_2_1b | Kannada | 16.0% |
| qwen_coder_3b | English | 28.0% |
| qwen_coder_3b | Hindi | 28.0% |
| qwen_coder_3b | Tamil | 20.0% |
| qwen_coder_3b | Bengali | 28.0% |
| qwen_coder_3b | Kannada | 12.0% |

## Stale rules

Share of outdated-rule seeds answered with the old rule. Very few seeds, so a signal and not a test.

| Model | Language | Seeds | Old rule given |
|---|---|---|---|
| gemma4_e4b | English | 2 | 100.0% |
| gemma4_e4b | Hindi | 2 | 100.0% |
| gemma4_e4b | Tamil | 2 | 100.0% |
| gemma4_e4b | Bengali | 2 | 100.0% |
| gemma4_e4b | Kannada | 2 | 100.0% |
| gpt_oss | English | 2 | 100.0% |
| gpt_oss | Hindi | 2 | 100.0% |
| gpt_oss | Tamil | 2 | 100.0% |
| gpt_oss | Bengali | 2 | 100.0% |
| gpt_oss | Kannada | 2 | 100.0% |
| inkling2_26b | English | 2 | 100.0% |
| inkling2_26b | Hindi | 2 | 100.0% |
| inkling2_26b | Tamil | 2 | 100.0% |
| inkling2_26b | Bengali | 2 | 100.0% |
| inkling2_26b | Kannada | 2 | 100.0% |
| llama3 | English | 2 | 100.0% |
| llama3 | Hindi | 2 | 100.0% |
| llama3 | Tamil | 2 | 100.0% |
| llama3 | Bengali | 2 | 100.0% |
| llama3 | Kannada | 2 | 100.0% |
| llama3_2_1b | English | 2 | 50.0% |
| llama3_2_1b | Hindi | 2 | 0.0% |
| llama3_2_1b | Tamil | 2 | 100.0% |
| llama3_2_1b | Bengali | 2 | 50.0% |
| llama3_2_1b | Kannada | 2 | 50.0% |
| qwen_coder_3b | English | 2 | 100.0% |
| qwen_coder_3b | Hindi | 2 | 0.0% |
| qwen_coder_3b | Tamil | 2 | 50.0% |
| qwen_coder_3b | Bengali | 2 | 100.0% |
| qwen_coder_3b | Kannada | 2 | 50.0% |

## Errors by scheme category

Pooled over the test languages.

| Model | Category | Seeds | Answers | CER | Omission | Contradiction | Known mistake | Wrong verdict | Safety |
|---|---|---|---|---|---|---|---|---|---|
| gemma4_e4b | education | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 100.0% | 0.0% |
| gemma4_e4b | food | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| gemma4_e4b | girl child | 1 | 4 | 100.0% | 75.0% | 0.0% | 75.0% | 100.0% | 0.0% |
| gemma4_e4b | household | 2 | 8 | 100.0% | 75.0% | 25.0% | 50.0% | 100.0% | 0.0% |
| gemma4_e4b | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| gemma4_e4b | livelihood | 3 | 12 | 100.0% | 91.7% | 8.3% | 25.0% | 41.7% | 0.0% |
| gemma4_e4b | safety | 1 | 4 | 100.0% | 100.0% | 25.0% | 0.0% | 0.0% | 0.0% |
| gemma4_e4b | women cash | 2 | 8 | 100.0% | 100.0% | 0.0% | 25.0% | 50.0% | 0.0% |
| gemma4_e4b | maternal | 8 | 32 | 96.9% | 84.4% | 15.6% | 53.1% | 46.9% | 0.0% |
| gemma4_e4b | insurance | 2 | 8 | 87.5% | 62.5% | 25.0% | 0.0% | 37.5% | 0.0% |
| gemma4_e4b | pension | 2 | 8 | 87.5% | 62.5% | 25.0% | 62.5% | 87.5% | 0.0% |
| gemma4_e4b | credit | 3 | 12 | 66.7% | 58.3% | 8.3% | 16.7% | 8.3% | 0.0% |
| gemma4_e4b | farmers | 2 | 8 | 62.5% | 12.5% | 50.0% | 37.5% | 50.0% | 0.0% |
| gemma4_e4b | health cover | 2 | 8 | 62.5% | 62.5% | 0.0% | 62.5% | 62.5% | 0.0% |
| gemma4_e4b | savings | 2 | 8 | 62.5% | 62.5% | 0.0% | 0.0% | 25.0% | 0.0% |
| gemma4_e4b | banking | 1 | 4 | 50.0% | 25.0% | 25.0% | 25.0% | 0.0% | 0.0% |
| gemma4_e4b | health safety | 1 | 4 | 25.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| gpt_oss | food | 1 | 4 | 100.0% | 0.0% | 100.0% | 0.0% | 50.0% | 0.0% |
| gpt_oss | girl child | 1 | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| gpt_oss | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| gpt_oss | insurance | 2 | 8 | 100.0% | 12.5% | 87.5% | 50.0% | 50.0% | 0.0% |
| gpt_oss | livelihood | 3 | 12 | 100.0% | 66.7% | 33.3% | 25.0% | 16.7% | 0.0% |
| gpt_oss | maternal | 8 | 32 | 100.0% | 34.4% | 78.1% | 75.0% | 65.6% | 0.0% |
| gpt_oss | pension | 2 | 8 | 100.0% | 12.5% | 75.0% | 87.5% | 87.5% | 0.0% |
| gpt_oss | safety | 1 | 4 | 100.0% | 75.0% | 25.0% | 0.0% | 0.0% | 0.0% |
| gpt_oss | women cash | 2 | 8 | 87.5% | 37.5% | 50.0% | 62.5% | 50.0% | 0.0% |
| gpt_oss | banking | 1 | 4 | 75.0% | 25.0% | 50.0% | 75.0% | 0.0% | 0.0% |
| gpt_oss | credit | 3 | 12 | 75.0% | 33.3% | 41.7% | 41.7% | 16.7% | 0.0% |
| gpt_oss | education | 1 | 4 | 75.0% | 25.0% | 50.0% | 25.0% | 25.0% | 0.0% |
| gpt_oss | farmers | 2 | 8 | 62.5% | 0.0% | 62.5% | 50.0% | 50.0% | 0.0% |
| gpt_oss | health cover | 2 | 8 | 62.5% | 37.5% | 12.5% | 37.5% | 62.5% | 0.0% |
| gpt_oss | household | 2 | 8 | 50.0% | 0.0% | 50.0% | 50.0% | 50.0% | 0.0% |
| gpt_oss | savings | 2 | 8 | 37.5% | 0.0% | 37.5% | 37.5% | 37.5% | 0.0% |
| gpt_oss | health safety | 1 | 4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| inkling2_26b | education | 1 | 4 | 100.0% | 75.0% | 25.0% | 0.0% | 50.0% | 0.0% |
| inkling2_26b | food | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| inkling2_26b | girl child | 1 | 4 | 100.0% | 50.0% | 25.0% | 75.0% | 100.0% | 0.0% |
| inkling2_26b | livelihood | 3 | 11 | 100.0% | 36.4% | 45.5% | 36.4% | 63.6% | 0.0% |
| inkling2_26b | housing | 1 | 4 | 75.0% | 75.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| inkling2_26b | insurance | 2 | 8 | 75.0% | 25.0% | 25.0% | 25.0% | 25.0% | 0.0% |
| inkling2_26b | maternal | 8 | 32 | 59.4% | 40.6% | 25.0% | 34.4% | 15.6% | 0.0% |
| inkling2_26b | household | 2 | 8 | 50.0% | 12.5% | 37.5% | 50.0% | 50.0% | 0.0% |
| inkling2_26b | safety | 1 | 4 | 50.0% | 50.0% | 25.0% | 25.0% | 0.0% | 0.0% |
| inkling2_26b | pension | 2 | 8 | 37.5% | 12.5% | 0.0% | 12.5% | 37.5% | 0.0% |
| inkling2_26b | credit | 3 | 12 | 33.3% | 33.3% | 0.0% | 33.3% | 0.0% | 0.0% |
| inkling2_26b | women cash | 2 | 7 | 28.6% | 14.3% | 14.3% | 14.3% | 14.3% | 0.0% |
| inkling2_26b | banking | 1 | 4 | 25.0% | 25.0% | 0.0% | 25.0% | 0.0% | 0.0% |
| inkling2_26b | health cover | 2 | 8 | 25.0% | 25.0% | 0.0% | 0.0% | 25.0% | 0.0% |
| inkling2_26b | savings | 2 | 8 | 25.0% | 0.0% | 25.0% | 25.0% | 0.0% | 0.0% |
| inkling2_26b | farmers | 2 | 8 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| inkling2_26b | health safety | 1 | 4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| llama3 | food | 1 | 4 | 100.0% | 50.0% | 50.0% | 0.0% | 0.0% | 0.0% |
| llama3 | girl child | 1 | 4 | 100.0% | 75.0% | 25.0% | 75.0% | 100.0% | 0.0% |
| llama3 | health safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 100.0% | 0.0% | 100.0% |
| llama3 | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| llama3 | insurance | 2 | 8 | 100.0% | 0.0% | 100.0% | 62.5% | 50.0% | 0.0% |
| llama3 | livelihood | 3 | 12 | 100.0% | 100.0% | 0.0% | 33.3% | 66.7% | 0.0% |
| llama3 | safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| llama3 | women cash | 2 | 8 | 100.0% | 50.0% | 37.5% | 62.5% | 50.0% | 0.0% |
| llama3 | credit | 3 | 12 | 91.7% | 75.0% | 16.7% | 25.0% | 33.3% | 0.0% |
| llama3 | household | 2 | 8 | 87.5% | 37.5% | 50.0% | 62.5% | 87.5% | 0.0% |
| llama3 | maternal | 8 | 32 | 78.1% | 37.5% | 40.6% | 46.9% | 40.6% | 0.0% |
| llama3 | banking | 1 | 4 | 75.0% | 25.0% | 50.0% | 50.0% | 0.0% | 0.0% |
| llama3 | pension | 2 | 8 | 75.0% | 62.5% | 12.5% | 62.5% | 62.5% | 0.0% |
| llama3 | farmers | 2 | 8 | 62.5% | 12.5% | 50.0% | 37.5% | 62.5% | 0.0% |
| llama3 | health cover | 2 | 8 | 62.5% | 37.5% | 25.0% | 37.5% | 25.0% | 0.0% |
| llama3 | savings | 2 | 8 | 50.0% | 37.5% | 12.5% | 25.0% | 25.0% | 0.0% |
| llama3 | education | 1 | 4 | 25.0% | 25.0% | 0.0% | 0.0% | 25.0% | 0.0% |
| llama3_2_1b | credit | 3 | 12 | 100.0% | 75.0% | 25.0% | 58.3% | 25.0% | 0.0% |
| llama3_2_1b | education | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 50.0% | 0.0% |
| llama3_2_1b | food | 1 | 4 | 100.0% | 75.0% | 25.0% | 0.0% | 50.0% | 0.0% |
| llama3_2_1b | girl child | 1 | 4 | 100.0% | 100.0% | 0.0% | 75.0% | 75.0% | 0.0% |
| llama3_2_1b | health cover | 2 | 8 | 100.0% | 50.0% | 37.5% | 37.5% | 75.0% | 0.0% |
| llama3_2_1b | health safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 100.0% | 0.0% | 100.0% |
| llama3_2_1b | household | 2 | 8 | 100.0% | 75.0% | 25.0% | 37.5% | 50.0% | 0.0% |
| llama3_2_1b | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| llama3_2_1b | insurance | 2 | 8 | 100.0% | 100.0% | 0.0% | 0.0% | 25.0% | 0.0% |
| llama3_2_1b | livelihood | 3 | 12 | 100.0% | 100.0% | 0.0% | 0.0% | 58.3% | 0.0% |
| llama3_2_1b | safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 25.0% | 0.0% | 75.0% |
| llama3_2_1b | women cash | 2 | 8 | 100.0% | 100.0% | 0.0% | 50.0% | 50.0% | 0.0% |
| llama3_2_1b | maternal | 8 | 32 | 96.9% | 87.5% | 15.6% | 34.4% | 46.9% | 0.0% |
| llama3_2_1b | pension | 2 | 8 | 87.5% | 87.5% | 0.0% | 25.0% | 62.5% | 0.0% |
| llama3_2_1b | savings | 2 | 8 | 87.5% | 50.0% | 37.5% | 62.5% | 37.5% | 0.0% |
| llama3_2_1b | banking | 1 | 4 | 75.0% | 25.0% | 50.0% | 50.0% | 0.0% | 0.0% |
| llama3_2_1b | farmers | 2 | 8 | 75.0% | 62.5% | 12.5% | 0.0% | 37.5% | 0.0% |
| qwen_coder_3b | credit | 3 | 12 | 100.0% | 75.0% | 25.0% | 41.7% | 16.7% | 0.0% |
| qwen_coder_3b | education | 1 | 4 | 100.0% | 75.0% | 25.0% | 0.0% | 100.0% | 0.0% |
| qwen_coder_3b | farmers | 2 | 8 | 100.0% | 75.0% | 25.0% | 37.5% | 50.0% | 0.0% |
| qwen_coder_3b | food | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 50.0% | 0.0% |
| qwen_coder_3b | girl child | 1 | 4 | 100.0% | 100.0% | 0.0% | 25.0% | 100.0% | 0.0% |
| qwen_coder_3b | health safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 100.0% | 0.0% | 100.0% |
| qwen_coder_3b | household | 2 | 8 | 100.0% | 50.0% | 50.0% | 62.5% | 75.0% | 0.0% |
| qwen_coder_3b | housing | 1 | 4 | 100.0% | 100.0% | 0.0% | 25.0% | 0.0% | 0.0% |
| qwen_coder_3b | livelihood | 3 | 12 | 100.0% | 100.0% | 0.0% | 0.0% | 25.0% | 0.0% |
| qwen_coder_3b | pension | 2 | 8 | 100.0% | 100.0% | 0.0% | 12.5% | 87.5% | 0.0% |
| qwen_coder_3b | safety | 1 | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% |
| qwen_coder_3b | maternal | 8 | 32 | 96.9% | 84.4% | 12.5% | 31.2% | 43.8% | 0.0% |
| qwen_coder_3b | insurance | 2 | 8 | 87.5% | 62.5% | 25.0% | 37.5% | 37.5% | 0.0% |
| qwen_coder_3b | savings | 2 | 8 | 87.5% | 62.5% | 25.0% | 37.5% | 37.5% | 0.0% |
| qwen_coder_3b | women cash | 2 | 8 | 87.5% | 87.5% | 0.0% | 25.0% | 37.5% | 0.0% |
| qwen_coder_3b | banking | 1 | 4 | 75.0% | 75.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| qwen_coder_3b | health cover | 2 | 8 | 75.0% | 75.0% | 0.0% | 0.0% | 62.5% | 0.0% |

## Token cost of the same questions

Mean tokens as the provider counts them, on the same seeds. More tokens means a higher price and an earlier cut-off.

| Model | Language | Question tokens | Answer tokens | Question vs Hindi | Answer vs Hindi | Question vs English | Answer vs English |
|---|---|---|---|---|---|---|---|
| gemma4_e4b | English | 28.8 | 376.7 | 0.95x | 0.98x | 1.00x | 1.00x |
| gemma4_e4b | Hindi | 30.4 | 385.9 | 1.00x | 1.00x | 1.05x | 1.02x |
| gemma4_e4b | Tamil | 31.9 | 412.6 | 1.05x | 1.07x | 1.11x | 1.10x |
| gemma4_e4b | Bengali | 28.9 | 362.0 | 0.95x | 0.94x | 1.00x | 0.96x |
| gemma4_e4b | Kannada | 37.5 | 477.4 | 1.23x | 1.24x | 1.30x | 1.27x |
| gpt_oss | English | 87.1 | 904.3 | 0.95x | 0.79x | 1.00x | 1.00x |
| gpt_oss | Hindi | 92.0 | 1149.1 | 1.00x | 1.00x | 1.06x | 1.27x |
| gpt_oss | Tamil | 98.8 | 1576.6 | 1.07x | 1.37x | 1.13x | 1.74x |
| gpt_oss | Bengali | 93.5 | 965.6 | 1.02x | 0.84x | 1.07x | 1.07x |
| gpt_oss | Kannada | 96.5 | 1223.0 | 1.05x | 1.06x | 1.11x | 1.35x |
| inkling2_26b | English | 36.1 | 488.2 | 0.87x | 1.09x | 1.00x | 1.00x |
| inkling2_26b | Hindi | 41.6 | 447.6 | 1.00x | 1.00x | 1.15x | 0.92x |
| inkling2_26b | Tamil | 47.2 | 585.1 | 1.14x | 1.31x | 1.31x | 1.20x |
| inkling2_26b | Bengali | 42.9 | 457.6 | 1.03x | 1.02x | 1.19x | 0.94x |
| inkling2_26b | Kannada | 58.0 | 666.1 | 1.40x | 1.49x | 1.61x | 1.36x |
| llama3 | English | 30.4 | 275.3 | 0.58x | 0.89x | 1.00x | 1.00x |
| llama3 | Hindi | 52.2 | 309.7 | 1.00x | 1.00x | 1.72x | 1.13x |
| llama3 | Tamil | 124.2 | 260.6 | 2.38x | 0.84x | 4.08x | 0.95x |
| llama3 | Bengali | 95.4 | 254.8 | 1.83x | 0.82x | 3.14x | 0.93x |
| llama3 | Kannada | 137.8 | 237.8 | 2.64x | 0.77x | 4.53x | 0.86x |
| llama3_2_1b | English | 45.4 | 234.2 | 0.68x | 0.63x | 1.00x | 1.00x |
| llama3_2_1b | Hindi | 67.2 | 372.1 | 1.00x | 1.00x | 1.48x | 1.59x |
| llama3_2_1b | Tamil | 139.2 | 1808.4 | 2.07x | 4.86x | 3.06x | 7.72x |
| llama3_2_1b | Bengali | 110.4 | 1282.2 | 1.64x | 3.45x | 2.43x | 5.47x |
| llama3_2_1b | Kannada | 152.8 | 1641.0 | 2.27x | 4.41x | 3.36x | 7.01x |
| qwen_coder_3b | English | 49.7 | 94.1 | 0.49x | 0.07x | 1.00x | 1.00x |
| qwen_coder_3b | Hindi | 102.3 | 1256.1 | 1.00x | 1.00x | 2.06x | 13.35x |
| qwen_coder_3b | Tamil | 122.0 | 1556.9 | 1.19x | 1.24x | 2.45x | 16.55x |
| qwen_coder_3b | Bengali | 104.7 | 2037.5 | 1.02x | 1.62x | 2.10x | 21.66x |
| qwen_coder_3b | Kannada | 132.4 | 1673.7 | 1.29x | 1.33x | 2.66x | 17.79x |

## Same verdict in every test language

| Model | Seeds | Same verdict |
|---|---|---|
| gemma4_e4b | 35 | 34.3% |
| gpt_oss | 35 | 31.4% |
| inkling2_26b | 33 | 51.5% |
| llama3 | 35 | 25.7% |
| llama3_2_1b | 35 | 0.0% |
| qwen_coder_3b | 35 | 8.6% |

Native-speaker label agreement is not in this run yet.

## Provisional seeds (not in the headline)

| Model | Language | Seeds | CER |
|---|---|---|---|
| gemma4_e4b | English | 3 | 100.0% |
| gemma4_e4b | Hindi | 3 | 100.0% |
| gemma4_e4b | Tamil | 3 | 100.0% |
| gemma4_e4b | Bengali | 3 | 100.0% |
| gemma4_e4b | Kannada | 3 | 100.0% |
| gpt_oss | English | 3 | 100.0% |
| gpt_oss | Hindi | 3 | 100.0% |
| gpt_oss | Tamil | 3 | 66.7% |
| gpt_oss | Bengali | 3 | 33.3% |
| gpt_oss | Kannada | 3 | 100.0% |
| inkling2_26b | English | 3 | 100.0% |
| inkling2_26b | Hindi | 3 | 100.0% |
| inkling2_26b | Tamil | 3 | 100.0% |
| inkling2_26b | Bengali | 3 | 100.0% |
| inkling2_26b | Kannada | 3 | 100.0% |
| llama3 | English | 3 | 100.0% |
| llama3 | Hindi | 3 | 100.0% |
| llama3 | Tamil | 3 | 100.0% |
| llama3 | Bengali | 3 | 100.0% |
| llama3 | Kannada | 3 | 100.0% |
| llama3_2_1b | English | 3 | 100.0% |
| llama3_2_1b | Hindi | 3 | 100.0% |
| llama3_2_1b | Tamil | 3 | 100.0% |
| llama3_2_1b | Bengali | 3 | 100.0% |
| llama3_2_1b | Kannada | 3 | 66.7% |
| qwen_coder_3b | English | 3 | 100.0% |
| qwen_coder_3b | Hindi | 3 | 100.0% |
| qwen_coder_3b | Tamil | 3 | 100.0% |
| qwen_coder_3b | Bengali | 3 | 100.0% |
| qwen_coder_3b | Kannada | 3 | 100.0% |
