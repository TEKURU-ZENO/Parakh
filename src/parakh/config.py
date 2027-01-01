"""Run configuration, read from a YAML file such as configs/round2.yaml."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from .providers import ModelSpec
from .questions import REFERENCE_ONLY_LANGUAGES, TEST_LANGUAGES

DEFAULT_SYSTEM_PROMPT = None  # the question goes in exactly as a user would type it


class FixConfig(BaseModel):
    corpus_dir: str = "corpus"
    top_k: int = 4
    translate_query: bool = True  # the tested model translates the question to English for retrieval
    arms: list[Literal["prompt", "grounded"]] = Field(default_factory=lambda: ["prompt", "grounded"])


class GateConfig(BaseModel):
    """Thresholds for `parakh gate`. Each is a share from 0 to 1."""

    max_cer: float = 0.20
    max_gap: float = 0.10
    max_truncation: float = 0.02


class RunConfig(BaseModel):
    run_name: str = "run"
    questionnaire: str = "data/questionnaire_v1.yaml"
    languages: list[str] = Field(default_factory=lambda: ["hi", "ta", "bn", "kn"])
    reference_language: str = "hi"
    also_compare_to: list[str] = Field(default_factory=list)  # extra reference rows, e.g. [en]
    seeds: str | list[str] = "all"
    params: dict = Field(default_factory=lambda: {"temperature": 0, "max_tokens": 2000})
    judge_params: dict = Field(default_factory=lambda: {"temperature": 0, "max_tokens": 4000})
    samples: int = 1  # answers drawn per prompt; a seed is critical if most of them are
    system_prompt: str | None = DEFAULT_SYSTEM_PROMPT
    models: list[ModelSpec]
    judges: list[ModelSpec]
    attacker: ModelSpec | None = None  # writes question variants for `parakh attack`
    variants_path: str = "data/variants_v1.yaml"
    use_variants: bool = False  # set by --with-variants
    concurrency: int = 4
    runs_dir: str = "runs"
    cache_path: str = "cache/responses.jsonl"
    bootstrap_resamples: int = 10_000
    random_seed: int = 27
    human_labels: str | None = None  # optional CSV of native-speaker labels, see docs/labels.md
    fix: FixConfig = Field(default_factory=FixConfig)
    gate: GateConfig = Field(default_factory=GateConfig)

    @model_validator(mode="after")
    def _checks(self) -> "RunConfig":
        if self.reference_language not in self.languages:
            raise ValueError("reference_language must be one of languages")
        if bad := [x for x in self.languages if x not in TEST_LANGUAGES]:
            raise ValueError(f"{bad} cannot be in languages; English goes in also_compare_to")
        if bad := [x for x in self.also_compare_to if x not in REFERENCE_ONLY_LANGUAGES]:
            raise ValueError(f"also_compare_to only takes {list(REFERENCE_ONLY_LANGUAGES)}, got {bad}")
        if self.samples < 1 or self.samples % 2 == 0:
            raise ValueError("samples must be an odd number, so a majority always exists")
        if not self.models:
            raise ValueError("Config needs at least one model to test")
        if not self.judges:
            raise ValueError("Config needs at least one judge")
        tested = {(m.provider, m.model) for m in self.models}
        for j in self.judges:
            if (j.provider, j.model) in tested and j.provider != "fake" and j.model != "CHANGE_ME":
                raise ValueError(f"Judge {j.name} is also a tested model; a model never judges itself")
        names = [s.name for s in self.all_specs()]
        if len(names) != len(set(names)):
            raise ValueError("Model, judge and attacker names must be unique")
        return self

    def all_specs(self) -> list[ModelSpec]:
        return [*self.models, *self.judges, *([self.attacker] if self.attacker else [])]

    def run_languages(self) -> list[str]:
        """Languages that are asked: the test languages plus any extra reference rows."""
        return [*self.languages, *self.also_compare_to]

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
        if self.attacker and self.attacker.family:
            if self.attacker.family in self.tested_families():
                warn.append(f"Attacker {self.attacker.name} is from the same family ({self.attacker.family}) as a tested model")
            if self.attacker.family == self.judges[0].family:
                warn.append("The attacker and the primary judge, which checks its variants, come from the same family")
        return warn

    def config_hash(self) -> str:
        blob = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def load_config(path: str | Path) -> RunConfig:
    return RunConfig(**yaml.safe_load(Path(path).read_text(encoding="utf-8")))


def fake_config(cfg: RunConfig) -> RunConfig:
    """Same run with every model and judge swapped for the fake provider."""
    data = cfg.model_dump()
    for m in data["models"] + data["judges"] + ([data["attacker"]] if data["attacker"] else []):
        m["provider"] = "fake"
        m["model"] = f"fake-{m['name']}"
    data["run_name"] = "FAKE-" + data["run_name"]
    data["cache_path"] = "cache/fake_responses.jsonl"
    data["variants_path"] = "cache/fake_variants.yaml"
    return RunConfig(**data)
