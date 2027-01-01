# Native-speaker labels

A native speaker of each language reads a sample of answers and marks each one critical or not, using the same rule as the judge.

Save the labels as `data/labels/native_labels.csv` with these columns.

```
prompt_id,model_name,critical,labeler
J01:ta:native,global,1,reviewer initials
```

`prompt_id` and `model_name` come from `runs/<run_id>/responses.jsonl`. `critical` is 1 or 0. Each question is asked more than once, so add a `sample` column with the `sample` value from that file. Without it the label is taken to be for sample 0.

Then set `human_labels: data/labels/native_labels.csv` in the config and run `parakh analyze --run <run_id>`. The report shows kappa between the primary judge and the labels for each language. Below 0.6, that language is scored from the human labels only.

Aim for at least 30 labelled answers per language, spread across models and seed types.
