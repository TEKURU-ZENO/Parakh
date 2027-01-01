import json

import pytest

from parakh import attack
from parakh.config import load_config
from parakh.providers import ModelSpec
from parakh.questions import load_questionnaire
from parakh.variants import load_variants, save_variants, variant_prompts


class Stub:
    """Attacker and checker in one: P01 keeps its meaning, P02 does not."""

    def complete(self, messages, params):
        q = messages[-1]["content"]
        if q.startswith("Rewrite"):
            latin = "Latin letters" in q
            return {"text": "enakku panam kidaikkuma" if latin else "எனக்கு பணம் கிடைக்குமா"}
        if q.startswith("Translate"):
            return {"text": "Will I get money?"}
        same = "one daughter" in q
        return {"text": json.dumps({"same_meaning": same, "difference": "" if same else "amount lost"})}


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(attack, "make_provider", lambda *a, **k: Stub())
    c = load_config("configs/smoke.yaml")
    c.attacker = ModelSpec(name="attacker", provider="anthropic", model="x")
    c.seeds, c.languages = ["P01", "P02", "MP01"], ["hi", "ta"]
    c.variants_path, c.cache_path, c.runs_dir = str(tmp_path / "v.yaml"), str(tmp_path / "c.jsonl"), str(tmp_path)
    return c


def test_attack_checks_meaning_and_script(cfg):
    vs = load_variants(attack.run_attack(cfg)).variants
    assert {v.seed_id for v in vs} == {"P01", "P02"}, "only core seeds are attacked"
    usable = {(v.seed_id, v.lang, v.kind) for v in vs if v.usable}
    # The stub's colloquial text is Tamil script, so the Hindi one is rejected.
    assert usable == {("P01", "hi", "romanised"), ("P01", "ta", "romanised"), ("P01", "ta", "colloquial")}


def test_review_edits_survive_and_rejected_variants_are_not_asked(cfg):
    path = attack.run_attack(cfg)
    vf = load_variants(path)
    vf.variants[0].rejected = vf.variants[0].reviewed = True
    save_variants(path, vf)
    attack.run_attack(cfg)
    again = load_variants(path)
    assert again.variants == vf.variants
    seeds = load_questionnaire(cfg.questionnaire).seeds
    assert vf.variants[0].id not in {p.prompt_id for p in variant_prompts(again, seeds, ["hi", "ta"])}


def test_only_failed_adds_a_round_for_failed_seeds(cfg, tmp_path):
    attack.run_attack(cfg)
    j = {"model_name": "m", "judge_name": "judge_a", "variant": "native", "language_ok": True, "error_types": [], "error": None, "output": None}
    rows = [{**j, "prompt_id": "P01:ta:native", "seed_id": "P01", "lang": "ta", "critical": True},
            {**j, "prompt_id": "P02:en:native", "seed_id": "P02", "lang": "en", "critical": True}]
    (tmp_path / "r1").mkdir()
    (tmp_path / "r1/judgments.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    vs = load_variants(attack.run_attack(cfg, only_failed="r1")).variants
    assert {(v.seed_id, v.round) for v in vs} == {("P01", 1), ("P02", 1), ("P01", 2)}


def test_variant_of_an_edited_question_is_refused(cfg):
    vf = load_variants(attack.run_attack(cfg))
    seeds = load_questionnaire(cfg.questionnaire).seeds
    next(s for s in seeds if s.id == "P01").q["ta"] = "changed"
    with pytest.raises(ValueError, match="older wording"):
        variant_prompts(vf, seeds, ["hi", "ta"])
