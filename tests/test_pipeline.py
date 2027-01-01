import json

import pytest

from parakh.cli import main
from parakh.config import load_config
from parakh.providers import ModelSpec, ProviderError, make_provider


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


def test_end_to_end_fake_run_and_replay(tmp_path, monkeypatch):
    import shutil

    for d in ("data", "configs", "tests"):
        shutil.copytree(d, tmp_path / d)
    monkeypatch.chdir(tmp_path)
    main(["all", "--config", "configs/smoke.yaml", "--fake", "--with-fix"])
    runs = sorted((tmp_path / "runs").iterdir())
    assert len(runs) == 1
    run = runs[0]
    manifest = json.loads((run / "manifest.json").read_text())
    assert manifest["fake"] is True and manifest["search_off"] is True
    report = (run / "REPORT.md").read_text()
    assert report.startswith("> **FAKE RUN.**")
    results = json.loads((run / "results.json").read_text())
    assert {g["lang"] for g in results["gaps"]} == {"ta", "bn", "kn"}
    assert results["fix_effect"], "fix comparison should be present for held-out seeds"
    assert all(c["n_core"] > 0 for c in results["cells"])

    main(["replay", run.name])
    replayed = json.loads((tmp_path / "runs" / (run.name + "-replay") / "results.json").read_text())
    assert replayed["gaps"] == results["gaps"]
