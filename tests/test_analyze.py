import json

from parakh.analyze import analyze, collapse_samples, human_agreement, token_tax, truncation
from parakh.questions import load_questionnaire

SEEDS = load_questionnaire("data/questionnaire_v1.yaml").by_id()


def row(seed="P01", lang="ta", critical=True, sample=0, variant="native", rnd=1, types=None, model="m"):
    suffix = variant if variant == "native" else f"{variant}-{rnd}"
    return {"model_name": model, "judge_name": "j", "prompt_id": f"{seed}:{lang}:{suffix}", "seed_id": seed, "lang": lang,
            "variant": variant, "round": rnd, "sample": sample, "critical": critical,
            "error_types": types if types is not None else (["must_not"] if critical else []),
            "language_ok": True, "error": None, "output": {"implied_verdict": "eligible"}}


def run(rows, **kw):
    return analyze(rows, SEEDS, judges=["j"], languages=["hi", "ta"], ref="hi", resamples=200, random_seed=1,
                   human_labels=None, **kw)


def test_majority_of_samples_decides():
    [r] = collapse_samples([row(critical=c, sample=i) for i, c in enumerate([True, False, True])], "j", SEEDS)
    assert r["critical"] is True and r["unstable"] is True and r["error_types"] == ["must_not"]
    [r] = collapse_samples([row(critical=False, sample=i) for i in range(3)], "j", SEEDS)
    assert r["critical"] is False and r["unstable"] is False


def test_recent_change_counts_only_as_stale():
    res = run([row("N01", "hi", False), row("N01", "ta", True, types=["must_not", "stale_rule"])])
    assert all(c["n_core"] == 0 for c in res["cells"])
    assert {s["lang"]: s["stale_rule_rate"] for s in res["stale_rules"]} == {"hi": 0.0, "ta": 1.0}


def test_variants_stay_out_of_the_headline_and_adaptive_out_of_the_test():
    rows = [row(critical=False), row(critical=True, variant="romanised"), row(critical=True, variant="romanised", rnd=2)]
    res = run(rows)
    assert res["cells"][0]["cer"] == 0.0
    [v] = res["variant_effect"]
    assert (v["n"], v["cer_native"], v["cer_variant"], v["mcnemar_b"]) == (1, 0.0, 1.0, 1)
    assert res["adaptive"][0]["seeds_broken"] == 1


def test_fix_arms_use_the_same_seeds():
    rows = [row(s, "ta", True) for s in ("P04", "J03")]
    rows += [row(s, "ta", False, variant="native+prompt", model="m+prompt") for s in ("P04", "J03")]
    rows += [row("P04", "ta", False, variant="native+fix", model="m+fix")]
    [f] = run(rows)["fix_effect"]
    assert f["n_held_out"] == 1 and (f["cer_plain"], f["cer_prompt"], f["cer_grounded"]) == (1.0, 0.0, 0.0)


def resp(lang, asked, answered, **kw):
    return {"model_name": "m", "seed_id": "P01", "lang": lang, "variant": "native", "error": None,
            "finish_reason": "stop", "truncated": False, "usage": {"prompt_tokens": asked, "completion_tokens": answered}, **kw}


def test_token_tax_and_truncation():
    rs = [resp("hi", 10, 100), resp("ta", 30, 250, truncated=True)]
    rs[1]["usage"]["completion_tokens_details"] = {"reasoning_tokens": 50}
    ta = token_tax(rs, ["hi"])[1]
    assert (ta["lang"], ta["question_ratio_hi"], ta["answer_ratio_hi"]) == ("ta", 3.0, 2.0)
    assert [t["truncation_rate"] for t in truncation(rs)] == [0.0, 1.0]
    json.dumps(run([row()], responses=rs))


def test_two_ways_of_saying_no_are_the_same_verdict():
    hi, ta = row(lang="hi"), row(lang="ta")
    hi["output"], ta["output"] = {"implied_verdict": "not_eligible"}, {"implied_verdict": "premise_false"}
    assert run([hi, ta])["consistency"][0]["same_verdict_all_languages"] == 1.0


def test_blank_human_labels_are_skipped(tmp_path):
    path = tmp_path / "labels.csv"
    path.write_text("prompt_id,model_name,sample,critical,labeler\nA:ta,m,0,1,x\nB:ta,m,0,,\n", encoding="utf-8")
    judgments = [{"judge_name": "j", "model_name": "m", "prompt_id": p, "lang": "ta", "critical": True} for p in ("A:ta", "B:ta")]
    assert [r["n"] for r in human_agreement(judgments, "j", str(path))] == [1]
