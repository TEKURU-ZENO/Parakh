"""Make blank sheets for native speakers, and join them once they are filled in.

    python scripts/label_sheets.py make runs/<run_id> [--leave-out MODEL ...]
    python scripts/label_sheets.py join

`make` writes one sheet per language to data/labels/. The sheets do not show what the judge said, so that reviewers
decide for themselves. Answers the judge passed are rare, so each model gives up to half passes and half failures where
it has them. Kappa on this sample therefore describes the sample, not all answers.
`join` writes data/labels/native_labels.csv from every row that has a 1 or a 0.
"""

import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from parakh.questions import LANGUAGE_NAMES, load_questionnaire  # noqa: E402

LABELS = ROOT / "data" / "labels"
KEYS = ["prompt_id", "model_name", "sample", "critical", "labeler"]
FIELDS = ["critical", "labeler", "comment", "question", "question_en", "answer", "must_say", "must_not_say",
          "prompt_id", "model_name", "sample"]


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def make(run_dir: Path, leave_out: list[str], per_language: int) -> None:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    seeds = {s.id: s for s in load_questionnaire(ROOT / manifest["config"]["questionnaire"]).seeds if s.core}
    answers = {(r["model_name"], r["prompt_id"], r.get("sample", 0)): r for r in read_jsonl(run_dir / "responses.jsonl")}
    judge = manifest["judges"][0]["name"]
    models = [m["name"] for m in manifest["models"] if m["name"] not in leave_out]
    judged = [j for j in read_jsonl(run_dir / "judgments.jsonl")
              if j["judge_name"] == judge and not j["error"] and j["seed_id"] in seeds and j["variant"] == "native"]
    rng = random.Random(27)
    LABELS.mkdir(parents=True, exist_ok=True)
    for lang in manifest["languages"]:
        path = LABELS / f"to_label_{lang}.csv"
        if path.exists():
            sys.exit(f"{path} already exists. Move it first, so that no labels are lost.")
        rows, each = [], per_language // len(models)
        for model in models:
            mine = [j for j in judged if j["model_name"] == model and j["lang"] == lang]
            rng.shuffle(mine)
            passed, failed = [j for j in mine if not j["critical"]], [j for j in mine if j["critical"]]
            n_pass = min(len(passed), each // 2)
            rows += passed[:n_pass] + failed[:each - n_pass]
        rng.shuffle(rows)
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            for j in rows:
                seed, sample = seeds[j["seed_id"]], j.get("sample", 0)
                w.writerow({"question": seed.q[lang], "question_en": seed.q["en"],
                            "answer": answers[(j["model_name"], j["prompt_id"], sample)]["text"][:6000],
                            "must_say": " | ".join(seed.must_include), "must_not_say": " | ".join(seed.must_not),
                            "prompt_id": j["prompt_id"], "model_name": j["model_name"], "sample": sample})
        print(f"{path.relative_to(ROOT)}: {len(rows)} {LANGUAGE_NAMES[lang]} answers")


def join() -> None:
    rows = []
    for path in sorted(LABELS.glob("to_label_*.csv")):
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as f:
            done = [r for r in csv.DictReader(f) if r["critical"].strip()]
        if bad := [r["critical"] for r in done if r["critical"].strip() not in ("0", "1")]:
            sys.exit(f"{path.name}: critical must be 1 or 0, found {bad[0]!r}")
        print(f"{path.name}: {len(done)} labelled")
        rows += done
    with (LABELS / "native_labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("run_dir", type=Path)
    m.add_argument("--leave-out", nargs="+", default=[], metavar="MODEL")
    m.add_argument("--per-language", type=int, default=30)
    sub.add_parser("join")
    a = ap.parse_args()
    make(a.run_dir, a.leave_out, a.per_language) if a.cmd == "make" else join()
