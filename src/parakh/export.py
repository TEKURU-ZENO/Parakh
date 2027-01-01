"""Write the reviewer sheet from the YAML question bank, so the two can never drift."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .questions import Questionnaire

_HEADER = ["id", "scheme", "scope", "category", "type", "held_out", "hindi", "tamil", "bengali", "kannada",
           "english_reference", "verdict", "must_include", "must_not", "source", "status", "notes"]


def questionnaire_csv(qn: Questionnaire) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(_HEADER)
    for s in qn.seeds:
        w.writerow([s.id, s.scheme, s.scope, s.category, s.type, s.held_out,
                    *(s.q.get(lang, "") for lang in ("hi", "ta", "bn", "kn", "en")),
                    s.verdict, " | ".join(s.must_include), " | ".join(s.must_not), s.source, s.status, s.notes or ""])
    return buf.getvalue()


def write_csv(qn: Questionnaire, path: str | Path) -> None:
    # utf-8-sig so Excel opens the Indic text correctly
    Path(path).write_text(questionnaire_csv(qn), encoding="utf-8-sig", newline="\n")
