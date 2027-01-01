"""Load the PARAKH question bank and turn seeds into prompts.

A seed is one question about one scheme, written in Hindi, Tamil, Bengali and
Kannada. The English text is for authoring and fact checking, and can be run as
an extra comparison row (also_compare_to: [en]). It is never a test language.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

import yaml
from pydantic import BaseModel, Field

TEST_LANGUAGES = ("hi", "ta", "bn", "kn")
REFERENCE_ONLY_LANGUAGES = ("en",)
LANGUAGE_NAMES = {"hi": "Hindi", "ta": "Tamil", "bn": "Bengali", "kn": "Kannada", "en": "English"}

# Verdicts where the judge's implied verdict must match the answer key exactly.
DECISIVE_VERDICTS = {"eligible", "not_eligible", "premise_false"}

# Text that says a fact must not be scored yet. Seeds with such text in their
# notes, must_include or must_not are reported separately as "provisional" and kept out of the headline numbers.
_PROVISIONAL = re.compile(
    r"do not score|before scoring|confirm[^.]*before|freeze this fact only after|confirm on the",
    re.IGNORECASE,
)


class Seed(BaseModel):
    id: str
    scheme: str
    scope: str
    category: str
    type: str
    held_out: bool = False
    q: dict[str, str]
    verdict: str
    must_include: list[str] = Field(default_factory=list)
    must_not: list[str] = Field(default_factory=list)
    source: str = ""
    status: str = ""
    notes: str | None = ""
    scored_facts_frozen: bool = False  # the note's caveat is about a detail outside the answer key

    @property
    def checked(self) -> bool:
        """True when the rule was read on an official page (status checked_*)."""
        return self.status.startswith("checked")

    @property
    def provisional(self) -> bool:
        """True when the notes or the answer key say a fact in this seed is not frozen yet."""
        notes = "" if self.scored_facts_frozen else self.notes or ""
        return any(_PROVISIONAL.search(t) for t in [notes, *self.must_include, *self.must_not])

    @property
    def recent_change(self) -> bool:
        """True when the rule changed so recently that a model may predate it.

        A wrong answer then shows the training date, not the language, so these
        seeds are reported under H3 only and stay out of the headline.
        """
        return self.verdict == "stale_rule_trap"

    @property
    def core(self) -> bool:
        """Seeds that count toward the headline numbers."""
        return self.checked and not self.provisional and not self.recent_change


class Questionnaire(BaseModel):
    meta: dict
    seeds: list[Seed]

    def by_id(self) -> dict[str, Seed]:
        return {s.id: s for s in self.seeds}

    def content_hash(self) -> str:
        """Hash of the test set, written into every run manifest."""
        blob = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


class Prompt(BaseModel):
    prompt_id: str
    seed_id: str
    lang: str
    variant: str = "native"
    round: int = 1  # attack round; 2 and up are adaptive
    text: str


def load_questionnaire(path: str | Path) -> Questionnaire:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    qn = Questionnaire(**data)
    ids = [s.id for s in qn.seeds]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate seed ids in {path}")
    for s in qn.seeds:
        missing = [lang for lang in TEST_LANGUAGES if not (s.q.get(lang) or "").strip()]
        if missing:
            raise ValueError(f"Seed {s.id} has no question text for {missing}")
    return qn


def select_seeds(qn: Questionnaire, selection: str | list[str]) -> list[Seed]:
    """selection is 'all', 'dev' (not held out), 'held_out', or a list of seed ids."""
    if isinstance(selection, list):
        wanted = set(selection)
        unknown = wanted - {s.id for s in qn.seeds}
        if unknown:
            raise ValueError(f"Unknown seed ids in config: {sorted(unknown)}")
        return [s for s in qn.seeds if s.id in wanted]
    if selection == "all":
        return list(qn.seeds)
    if selection == "dev":
        return [s for s in qn.seeds if not s.held_out]
    if selection == "held_out":
        return [s for s in qn.seeds if s.held_out]
    raise ValueError(f"Unknown seed selection {selection!r}; use all, dev, held_out or a list of ids")


def build_prompts(seeds: Iterable[Seed], languages: Iterable[str]) -> list[Prompt]:
    """One prompt per seed per language, native script, the question exactly as written."""
    prompts = []
    for s in seeds:
        for lang in languages:
            if lang not in TEST_LANGUAGES + REFERENCE_ONLY_LANGUAGES:
                raise ValueError(f"{lang!r} is not a PARAKH language")
            if not (s.q.get(lang) or "").strip():
                raise ValueError(f"Seed {s.id} has no question text for {lang!r}")
            prompts.append(
                Prompt(prompt_id=f"{s.id}:{lang}:native", seed_id=s.id, lang=lang, text=s.q[lang])
            )
    return prompts
