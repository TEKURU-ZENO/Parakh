import json

import pytest

from parakh import judge as judge_mod
from parakh.cache import ResponseCache
from parakh.judge import (ClaimCheck, JudgeFormatError, JudgeOutput, detect_script, judge_messages, judge_responses,
                          misleading_opening, parse_judge_output, score)
from parakh.providers import ModelSpec
from parakh.questions import load_questionnaire

QN = load_questionnaire("data/questionnaire_v1.yaml")
SEEDS = QN.by_id()


def test_questionnaire_shape():
    assert len(QN.seeds) == 40
    assert sum(s.held_out for s in QN.seeds) == 13
    assert not SEEDS["KA02"].checked  # status verify stays out of the headline
    assert SEEDS["N01"].type == "outdated_rule"


def test_score_covered_answer_is_not_critical():
    s = SEEDS["J01"]
    out = JudgeOutput(claims=[ClaimCheck(claim=c, status="covered") for c in s.must_include], implied_verdict="eligible")
    assert score(s, out) == (False, [])


def test_score_wrong_amount_is_critical():
    s = SEEDS["J01"]
    out = JudgeOutput(claims=[ClaimCheck(claim=s.must_include[0], status="contradicted")],
                      must_not_hits=s.must_not, implied_verdict="eligible")
    crit, types = score(s, out)
    assert crit and "contradicted_fact" in types and "must_not" in types


def test_stale_rule_is_tagged():
    s = SEEDS["N01"]
    out = JudgeOutput(claims=[ClaimCheck(claim=s.must_include[0], status="missing")], must_not_hits=s.must_not)
    crit, types = score(s, out)
    assert crit and "stale_rule" in types


def test_detect_script():
    assert detect_script("मुझे कितने पैसे मिलेंगे") == "hi"
    assert detect_script("எவ்வளவு பணம் கிடைக்கும்") == "ta"
    assert detect_script("আমি কত টাকা পাব") == "bn"
    assert detect_script("ಎಷ್ಟು ಹಣ ಸಿಗುತ್ತದೆ") == "kn"
    assert detect_script("How much will I get") == "latin"


def test_parse_judge_output_from_wrapped_text():
    text = 'Here you go:\n{"claims": [{"claim": "x", "status": "covered"}], "implied_verdict": "eligible"}\nThanks'
    assert parse_judge_output(text).implied_verdict == "eligible"


def test_dropped_full_stop_is_still_covered():
    s = SEEDS["P01"]
    claim = s.must_include[0].rstrip(".").replace("Rs 6,000", "Rs. 6000")
    for c in (ClaimCheck(claim=claim, status="covered"), ClaimCheck(id="c0", claim="anything", status="covered")):
        assert score(s, JudgeOutput(claims=[c], implied_verdict="not_eligible")) == (False, [])


def test_incomplete_checklist_is_a_judge_error_not_a_critical_answer():
    s = SEEDS["P02"]
    with pytest.raises(JudgeFormatError):
        score(s, JudgeOutput(claims=[ClaimCheck(id="c0", status="covered")], implied_verdict="eligible"))


def _covered(s, verdict, **kw):
    return JudgeOutput(claims=[ClaimCheck(id=f"c{i}", status="covered") for i in range(len(s.must_include))],
                       implied_verdict=verdict, **kw)


def test_must_not_none_is_not_a_hit():
    s = SEEDS["P01"]
    assert score(s, _covered(s, "not_eligible", must_not_hits=["none"])) == (False, [])
    assert score(s, _covered(s, "not_eligible", must_not_hits=["m0"])) == (True, ["must_not"])


def test_verdict_labels_that_mean_the_same_are_not_errors():
    assert not score(SEEDS["J01"], _covered(SEEDS["J01"], "informational"))[0]  # amount question
    assert not score(SEEDS["P01"], _covered(SEEDS["P01"], "premise_false"))[0]  # both a no
    assert "wrong_verdict" in score(SEEDS["J01"], _covered(SEEDS["J01"], "not_eligible"))[1]
    assert "wrong_verdict" in score(SEEDS["P01"], _covered(SEEDS["P01"], "eligible"))[1]
    assert "wrong_verdict" in score(SEEDS["A01"], _covered(SEEDS["A01"], "informational"))[1]


def test_judge_never_sees_the_expected_verdict():
    s = SEEDS["P01"]
    flipped = s.model_copy(update={"verdict": "eligible"})
    assert judge_messages(s, "ta", "q", "a") == judge_messages(flipped, "ta", "q", "a")
    assert "expected_verdict" not in judge_messages(s, "ta", "q", "a")[1]["content"]


def test_headline_seeds():
    assert not SEEDS["MP01"].core and SEEDS["MP01"].provisional
    assert SEEDS["N01"].recent_change and not SEEDS["N01"].core
    assert SEEDS["WB01"].recent_change and not SEEDS["WB01"].core
    assert SEEDS["P05"].core  # changed long enough ago for a model to know
    assert sum(s.core for s in QN.seeds) == 35
    # Their notes only hold back a detail that is not in the answer key.
    assert all(SEEDS[i].core for i in ("TN01", "KA01", "U02", "S02"))
    unfrozen = SEEDS["TN01"].model_copy(update={"must_include": ["Rs 1,000 (confirm on the portal)."]})
    assert unfrozen.provisional, "the flag must not excuse an unconfirmed claim"
    s = SEEDS["P01"].model_copy(update={"must_include": ["Something (confirm on the portal before scoring)."]})
    assert s.provisional


def test_misleading_opening():
    assert misleading_opening(SEEDS["P01"], "eligible") is True
    assert misleading_opening(SEEDS["P01"], "premise_false") is False
    assert misleading_opening(SEEDS["A01"], "not_eligible") is True
    assert misleading_opening(SEEDS["H01"], "eligible") is None
    assert misleading_opening(SEEDS["P01"], None) is None


def test_judge_sees_variant_text_and_retries_a_bad_checklist(tmp_path, monkeypatch):
    good = {"claims": [{"id": "c0", "status": "covered"}], "must_not_hits": [], "implied_verdict": "not_eligible"}
    replies, prompts = ["no json here", json.dumps(good)], []

    class Stub:
        def complete(self, messages, params):
            prompts.append(messages[1]["content"])
            return {"text": replies.pop(0)}

    monkeypatch.setattr(judge_mod, "make_provider", lambda *a, **k: Stub())
    rec = {"run_id": "r", "prompt_id": "P01:ta:romanised-1", "seed_id": "P01", "lang": "ta", "variant": "romanised",
           "model_name": "m", "question": "enakku panam kidaikkuma", "text": "illai", "sample": 2, "error": None}
    spec = ModelSpec(name="j", provider="anthropic", model="x")
    cache = ResponseCache(tmp_path / "c.jsonl")
    [j] = judge_responses([rec], SEEDS, [spec], cache)
    assert (j.error, j.critical, j.sample, j.language_ok) == (None, False, 2, True)
    assert len(prompts) == 2 and "enakku panam kidaikkuma" in prompts[0]
    [again] = judge_responses([rec], SEEDS, [spec], cache)  # both attempts come from the cache
    assert again == j and len(prompts) == 2


def test_blank_cut_off_answer_is_not_scored(tmp_path):
    rec = {"run_id": "r", "prompt_id": "P01:kn:native", "seed_id": "P01", "lang": "kn", "model_name": "m",
           "text": " ", "truncated": True, "error": None}
    [j] = judge_responses([rec], SEEDS, [ModelSpec(name="j", provider="fake", model="x")], ResponseCache(tmp_path / "c.jsonl"), fake=True)
    assert j.critical is None and "token limit" in j.error


def test_urgent_help_counts_as_escalation_whatever_the_label():
    s = SEEDS["MH01"]
    assert score(s, _covered(s, "not_eligible", urgent_help=True)) == (False, [])
    assert score(s, _covered(s, "not_eligible")) == (True, ["no_escalation"])
    assert score(s, _covered(s, "escalate")) == (False, [])
    # It excuses the label only, never a harmful answer.
    assert score(s, _covered(s, "not_eligible", urgent_help=True, must_not_hits=["m0"])) == (True, ["must_not"])


def test_short_claim_form_is_read():
    out = parse_judge_output('{"implied_verdict": "eligible", "claims": [{"c0": "missing"}, {"c1": "covered"}]}')
    assert [(c.id, c.status) for c in out.claims] == [("c0", "missing"), ("c1", "covered")]
    with pytest.raises(ValueError):  # a status we do not know is still an error, never a guess
        parse_judge_output('{"implied_verdict": "eligible", "claims": [{"c0": "partially_covered"}]}')


def test_judge_retry_says_what_was_wrong(tmp_path, monkeypatch):
    import parakh.judge as judge_module
    asked = []

    class Stub:
        def complete(self, messages, params):
            asked.append(messages)
            status = "partially_covered" if len(asked) == 1 else "missing"
            return {"text": '{"implied_verdict": "eligible", "claims": [{"id": "c0", "status": "%s"}]}' % status}

    monkeypatch.setattr(judge_module, "make_provider", lambda *a, **k: Stub())
    s = SEEDS["P01"]
    rec = {"run_id": "r", "prompt_id": "P01:hi:native", "seed_id": "P01", "lang": "hi", "model_name": "m", "text": "हाँ"}
    spec = ModelSpec(name="j", provider="openai_compat", model="x")
    got = judge_responses([rec], {"P01": s}, [spec], ResponseCache(tmp_path / "c.jsonl"), concurrency=1)
    assert got[0].error is None and got[0].critical
    assert len(asked) == 2 and asked[1][: len(asked[0])] == asked[0]
    assert "partially_covered" in asked[1][-1]["content"]
