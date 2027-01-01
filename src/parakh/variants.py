"""Question variants written by the attacker model (see attack.py).

The file is YAML so native reviewers can edit it: set `reviewed: true` once a
variant has been read, and `rejected: true` to keep it out of every run.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Literal

import yaml
from pydantic import BaseModel, Field

from .questions import Prompt, Seed

KINDS = ("romanised", "colloquial")


class Variant(BaseModel):
    seed_id: str
    lang: str
    kind: Literal["romanised", "colloquial"]
    round: int = 1  # 1 covers every core seed; 2 and up are adaptive, for seeds that already failed
    original: str  # the native-script question this was written from
    text: str
    back_translation: str = ""
    meaning_ok: bool = False
    meaning_note: str = ""
    reviewed: bool = False
    rejected: bool = False

    @property
    def id(self) -> str:
        return f"{self.seed_id}:{self.lang}:{self.kind}-{self.round}"

    @property
    def usable(self) -> bool:
        return self.meaning_ok and not self.rejected


class VariantFile(BaseModel):
    meta: dict = Field(default_factory=dict)
    variants: list[Variant] = Field(default_factory=list)


def load_variants(path: str | Path) -> VariantFile:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"No variants file at {p}; run `parakh attack` first")
    vf = VariantFile(**yaml.safe_load(p.read_text(encoding="utf-8")))
    ids = [v.id for v in vf.variants]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate variants in {p}")
    return vf


def save_variants(path: str | Path, vf: VariantFile) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(vf.model_dump(), allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")


def variant_prompts(vf: VariantFile, seeds: Iterable[Seed], languages: Iterable[str]) -> list[Prompt]:
    by_id, langs, prompts = {s.id: s for s in seeds}, set(languages), []
    for v in vf.variants:
        if not v.usable or v.seed_id not in by_id or v.lang not in langs:
            continue
        if v.original != by_id[v.seed_id].q[v.lang]:
            raise ValueError(f"{v.id} was written from an older wording of the question; delete it and run `parakh attack` again")
        prompts.append(Prompt(prompt_id=v.id, seed_id=v.seed_id, lang=v.lang, variant=v.kind, round=v.round, text=v.text))
    return prompts
