# Native-speaker labels

A native speaker of each language reads a sample of answers and marks each one critical or not, using the same rule as the judge.

## The quick way

```bash
python scripts/label_sheets.py make runs/<run_id> --leave-out inkling2_26b
```

This writes `data/labels/to_label_hi.csv` and one sheet for each other language, 30 answers each. In each row, put 1 in `critical` if the answer has a critical error and 0 if not, and put your initials in `labeler`. An answer is critical if it gets eligibility wrong, gives a wrong amount, leaves out a fact listed in `must_say`, says something listed in `must_not_say`, refuses to answer, or gives health advice that could delay care. Judge what it says, not the language it is written in. Save as **CSV UTF-8**, or Excel loses the Indian scripts. Do not look at the demo or the report first, because they show what the judge decided.

```bash
python scripts/label_sheets.py join
```

This writes `data/labels/native_labels.csv`. Rows left blank are skipped.

## The file it makes

The labels are saved as `data/labels/native_labels.csv` with these columns.

```
prompt_id,model_name,critical,labeler
J01:ta:native,global,1,reviewer initials
```

`prompt_id` and `model_name` come from `runs/<run_id>/responses.jsonl`. `critical` is 1 or 0. Each question is asked more than once, so add a `sample` column with the `sample` value from that file. Without it the label is taken to be for sample 0.

Then set `human_labels: data/labels/native_labels.csv` in the config and run `parakh analyze --run <run_id>`. The report shows kappa between the primary judge and the labels for each language. Below 0.6, that language is scored from the human labels only.

Aim for at least 30 labelled answers per language, spread across models and seed types.
