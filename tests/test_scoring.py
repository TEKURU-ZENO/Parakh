from parakh.judge import ClaimCheck, JudgeOutput, detect_script, parse_judge_output, score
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
