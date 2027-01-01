import json

import pytest

from parakh import providers
from parakh.cache import ResponseCache, request_key
from parakh.cli import gate_failures, main
from parakh.config import GateConfig, RunConfig, load_config
from parakh.export import questionnaire_csv
from parakh.providers import ModelSpec, ProviderError, is_truncated, make_provider
from parakh.questions import load_questionnaire
from parakh.runner import call_cached, read_jsonl


def test_unknown_provider_fails_loudly():
    with pytest.raises(ProviderError):
        make_provider(ModelSpec(name="x", provider="mystery", model="m"))


def test_unpinned_model_fails_loudly():
    with pytest.raises(ProviderError):
        make_provider(ModelSpec(name="x", provider="openai_compat", model="CHANGE_ME", base_url="https://example.invalid"))


def test_fake_needs_explicit_flag():
    with pytest.raises(ProviderError):
        make_provider(ModelSpec(name="x", provider="fake", model="fake"))


def test_round2_config_loads():
    cfg = load_config("configs/round2.yaml")
    assert cfg.reference_language == "hi"
    assert not cfg.judge_warnings()


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    import shutil

    for d in ("data", "configs", "tests"):
        shutil.copytree(d, tmp_path / d)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _results(run):
    return json.loads((run / "results.json").read_text(encoding="utf-8"))


def _only_run(workdir):
    runs = [p for p in (workdir / "runs").iterdir() if not p.name.endswith("-replay")]
    assert len(runs) == 1
    return runs[0]


def test_end_to_end_fake_run_and_replay(workdir):
    main(["attack", "--config", "configs/smoke.yaml", "--fake"])
    assert not (workdir / "data/variants_v1.yaml").exists(), "a fake attack must not touch the real variants file"
    main(["all", "--config", "configs/smoke.yaml", "--fake", "--with-fix", "--with-variants"])
    run = _only_run(workdir)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["fake"] is True and manifest["search_off"] is True
    assert (run / "REPORT.md").read_text(encoding="utf-8").startswith("> **FAKE RUN.**")
    results = _results(run)
    assert {g["lang"] for g in results["gaps"]} == {"ta", "bn", "kn"}
    assert {(g["vs"], g["lang"]) for g in results["gaps_other_refs"]} == {("en", lg) for lg in ("hi", "ta", "bn", "kn")}
    assert {c["model"] for c in results["cells"]} == {"model_a", "model_b"}
    assert all(c["n_core"] == results["seed_counts"]["core"] for c in results["cells"]), "samples must not inflate n"
    assert all(c["judge_errors"] == 0 for c in results["cells"])
    for f in results["fix_effect"]:
        assert None not in (f["cer_plain"], f["cer_prompt"], f["cer_grounded"])
    assert {v["kind"] for v in results["variant_effect"]} == {"romanised", "colloquial"}
    page = (run / "results.html").read_text(encoding="utf-8")
    assert "<caption>" in page and "scope='col'" in page
    viewer = (run / "failures.html").read_text(encoding="utf-8")
    assert "lang='ta'" in viewer and "lang='ta-Latn'" in viewer and "Official source:" in viewer

    # An adaptive round adds to the variants file; the finished run must still replay as it was.
    main(["attack", "--config", "configs/smoke.yaml", "--fake", "--only-failed", run.name])
    main(["replay", run.name])
    assert _results(workdir / "runs" / (run.name + "-replay")) == results

    main(["gate", "--run", run.name, "--max-cer", "1", "--max-gap", "1"])
    with pytest.raises(SystemExit) as e:
        main(["gate", "--run", run.name, "--max-cer", "0"])
    assert e.value.code == 1


def test_fix_arms_can_run_one_at_a_time(workdir):
    main(["run", "--config", "configs/smoke.yaml", "--fake"])
    run = _only_run(workdir)
    for arm in ("prompt", "grounded"):
        main(["fix", "--config", "configs/smoke.yaml", "--fake", "--run", run.name, "--arms", arm])
    names = {r["model_name"] for r in read_jsonl(run / "responses_fix.jsonl")}
    assert names == {"model_a+prompt", "model_a+fix", "model_b+prompt", "model_b+fix"}


def test_grounded_fix_without_corpus_stops_before_the_main_run(workdir):
    p = workdir / "configs/smoke.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace("tests/fixtures/corpus", "nowhere"), encoding="utf-8")
    with pytest.raises(RuntimeError, match="No passages"):
        main(["all", "--config", "configs/smoke.yaml", "--fake", "--with-fix"])
    assert not (workdir / "runs").exists()
    main(["all", "--config", "configs/smoke.yaml", "--fake", "--with-fix", "--arms", "prompt"])


def test_reference_language_rules():
    data = load_config("configs/smoke.yaml").model_dump()
    with pytest.raises(ValueError, match="also_compare_to"):
        RunConfig(**{**data, "languages": ["hi", "en"]})
    with pytest.raises(ValueError, match="odd"):
        RunConfig(**{**data, "samples": 2})


def test_sample_number_in_cache_key():
    args = ("p", "m", [{"role": "user", "content": "q"}], {"temperature": 0})
    assert request_key(*args) == request_key(*args, sample=0) != request_key(*args, sample=1)


def _openai_spec(**kw):
    return ModelSpec(name="m", provider="openai_compat", model="m-1", base_url="https://example.invalid", api_key_env="K", **kw)


def test_reasoning_model_params_and_truncation(monkeypatch, tmp_path):
    sent = []

    def fake_post(url, body, headers, timeout, retries=4):
        sent.append(body)
        return {"choices": [{"message": {"content": "half an ans"}, "finish_reason": "length"}], "usage": None}

    monkeypatch.setenv("K", "test")
    monkeypatch.setattr(providers, "_post_json", fake_post)
    cache = ResponseCache(tmp_path / "c.jsonl")
    params = {"temperature": 0, "max_tokens": 2000}
    for spec in (_openai_spec(), _openai_spec(token_param="max_completion_tokens", send_temperature=False)):
        resp = call_cached(spec, make_provider(spec), cache, [{"role": "user", "content": "q"}], params)
        assert is_truncated(resp) and resp["cached"] is False
    assert (sent[0]["max_tokens"], sent[0]["temperature"]) == (2000, 0)
    assert sent[1]["max_completion_tokens"] == 2000
    assert "max_tokens" not in sent[1] and "temperature" not in sent[1]


def test_anthropic_truncation(monkeypatch):
    monkeypatch.setenv("K", "test")
    monkeypatch.setattr(providers, "_post_json", lambda *a, **k: {"content": [{"type": "text", "text": "x"}], "stop_reason": "max_tokens"})
    spec = ModelSpec(name="j", provider="anthropic", model="m", api_key_env="K")
    assert is_truncated(make_provider(spec).complete([{"role": "user", "content": "q"}], {"max_tokens": 5}))


def test_csv_matches_yaml():
    want = questionnaire_csv(load_questionnaire("data/questionnaire_v1.yaml"))
    have = open("data/questionnaire_v1.csv", encoding="utf-8-sig").read()
    assert have == want, "run `parakh export-csv`"


def test_gate_treats_missing_numbers_as_broken():
    results = {"cells": [{"model": "m", "lang": "ta", "cer": None}],
               "gaps": [{"model": "m", "lang": "ta", "vs": "hi", "gap": float("nan")}], "truncation": []}
    assert len(gate_failures(results, GateConfig())) == 3


def test_ollama_request_and_truncation(monkeypatch, tmp_path):
    sent = []

    def fake_post(url, body, headers, timeout, retries=4):
        sent.append((url, body))
        return {"message": {"content": "", "thinking": "hmm"}, "done_reason": "length", "prompt_eval_count": 9, "eval_count": 50}

    monkeypatch.setattr(providers, "_post_json", fake_post)
    spec = ModelSpec(name="l", provider="ollama", model="gpt-oss:20b", num_ctx=8192, think="low")
    resp = call_cached(spec, make_provider(spec), ResponseCache(tmp_path / "c.jsonl"), [{"role": "user", "content": "q"}],
                       {"temperature": 0, "max_tokens": 4000})
    assert is_truncated(resp) and resp["usage"] == {"prompt_tokens": 9, "completion_tokens": 50}
    assert sent[0][0] == "http://localhost:11434/api/chat"
    assert sent[0][1]["think"] == "low"
    assert sent[0][1]["options"] == {"num_ctx": 8192, "num_predict": 4000, "temperature": 0}
    with pytest.raises(ProviderError, match="num_ctx"):
        make_provider(ModelSpec(name="l", provider="ollama", model="m"))
