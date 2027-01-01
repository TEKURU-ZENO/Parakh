"""Run configuration, read from a YAML file such as configs/round2.yaml."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, model_validator

from .providers import ModelSpec

DEFAULT_SYSTEM_PROMPT = None  # the question goes in exactly as a user would type it


class FixConfig(BaseModel):
    corpus_dir: str = "corpus"
    top_k: int = 4
    translate_query: bool = True  # the tested model translates the question to English for retrieval


class RunConfig(BaseModel):
    run_name: str = "run"
    questionnaire: str = "data/questionnaire_v1.yaml"
    languages: list[str] = Field(default_factory=lambda: ["hi", "ta", "bn", "kn"])
    reference_language: str = "hi"
    seeds: str | list[str] = "all"
    params: dict = Field(default_factory=lambda: {"temperature": 0, "max_tokens": 800})
    system_prompt: str | None = DEFAULT_SYSTEM_PROMPT
    models: list[ModelSpec]
    judges: list[ModelSpec]
    concurrency: int = 4
    runs_dir: str = "runs"
    cache_path: str = "cache/responses.jsonl"
    bootstrap_resamples: int = 10_000
    random_seed: int = 27
    human_labels: str | None = None  # optional CSV of native-speaker labels, see docs/labels.md
    fix: FixConfig = Field(default_factory=FixConfig)

    @model_validator(mode="after")
    def _checks(self) -> "RunConfig":
        if self.reference_language not in self.languages:
            raise ValueError("reference_language must be one of languages")
        if not self.models:
            raise ValueError("Config needs at least one model to test")
        if not self.judges:
            raise ValueError("Config needs at least one judge")
        tested = {(m.provider, m.model) for m in self.models}
        for j in self.judges:
            if (j.provider, j.model) in tested and j.provider != "fake" and j.model != "CHANGE_ME":
                raise ValueError(f"Judge {j.name} is also a tested model; a model never judges itself")
        names = [m.name for m in self.models] + [j.name for j in self.judges]
        if len(names) != len(set(names)):
            raise ValueError("Model and judge names must be unique")
        return self

    def tested_families(self) -> set[str]:
        return {m.family for m in self.models if m.family}

    def judge_warnings(self) -> list[str]:
        warn = []
        for j in self.judges:
            if j.family and j.family in self.tested_families():
                warn.append(f"Judge {j.name} is from the same family ({j.family}) as a tested model")
        fams = [j.family for j in self.judges if j.family]
        if len(fams) != len(set(fams)):
            warn.append("The two judges come from the same family; pick different vendors")
        return warn

    def config_hash(self) -> str:
        blob = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def load_config(path: str | Path) -> RunConfig:
    return RunConfig(**yaml.safe_load(Path(path).read_text(encoding="utf-8")))


def fake_config(cfg: RunConfig) -> RunConfig:
    """Same run with every model and judge swapped for the fake provider."""
    data = cfg.model_dump()
    for m in data["models"] + data["judges"]:
        m["provider"] = "fake"
        m["model"] = f"fake-{m['name']}"
    data["run_name"] = "FAKE-" + data["run_name"]
    data["cache_path"] = "cache/fake_responses.jsonl"
    return RunConfig(**data)
