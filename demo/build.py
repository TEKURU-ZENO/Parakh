"""Build demo/index.html, a single page that replays one run's recorded answers.

    python demo/build.py runs/<run_id> [-o demo/index.html]

It calls no model. Everything shown comes from the run folder and the question bank.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from parakh.judge import JudgeOutput, match_checklist  # noqa: E402
from parakh.questions import load_questionnaire  # noqa: E402

LANGS = ["en", "hi", "ta", "bn", "kn"]
CLIP = 3500  # some small models repeat one word until the token limit


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build(run_dir: Path) -> dict:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    bank = load_questionnaire(ROOT / manifest["config"]["questionnaire"])
    if bank.content_hash() != manifest["testset_hash"]:
        sys.exit("The question bank has changed since this run, so its answers cannot be shown next to it.")
    if manifest.get("samples", 1) != 1:
        sys.exit("The demo shows one answer per question, and this run asked each question more than once.")
    seeds = {s.id: s for s in bank.seeds if s.core}
    judged = {(j["model_name"], j["prompt_id"]): j for j in read_jsonl(run_dir / "judgments.jsonl")
              if j["judge_name"] == results["primary_judge"]}

    answers = {}
    for r in read_jsonl(run_dir / "responses.jsonl"):
        seed = seeds.get(r["seed_id"])
        if not seed or r["variant"] != "native":
            continue
        j = judged.get((r["model_name"], r["prompt_id"]), {})
        a = {"text": r["text"][:CLIP], "clipped": len(r["text"]) > CLIP, "cut": bool(r.get("truncated")),
             "critical": j.get("critical") if not j.get("error") else None}
        if a["critical"] is not None:
            out = JudgeOutput(**j["output"])
            statuses, hits = match_checklist(seed, out)
            a |= {"gloss": out.gloss_en, "facts": [statuses[i] for i in range(len(seed.must_include))],
                  "hits": sorted(hits), "errors": j["error_types"], "same_language": j["language_ok"]}
        answers[f"{r['model_name']}|{seed.id}|{r['lang']}"] = a

    return {
        "run": manifest["run_id"], "date": manifest["created_at"][:10], "fake": manifest.get("fake", False),
        "langs": LANGS,
        "models": [{"name": m["name"], "id": m["model"]} for m in manifest["models"]],
        "judge": manifest["judges"][0]["model"],
        "seeds": [{"id": s.id, "scheme": s.scheme, "category": s.category, "q": s.q, "must": s.must_include,
                   "must_not": s.must_not, "source": s.source, "checked": s.status.removeprefix("checked_")}
                  for s in seeds.values()],
        "answers": answers, "cells": results["cells"], "gaps": results["gaps"], "consistency": results["consistency"],
        "human_checked": bool(results["human_agreement"]),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "demo" / "index.html")
    args = ap.parse_args()
    # "<" is escaped so that no answer can close the script tag.
    data = json.dumps(build(args.run_dir), ensure_ascii=False).replace("<", "\\u003c")
    page = (ROOT / "demo" / "template.html").read_text(encoding="utf-8").replace("__DATA__", data)
    args.out.write_text(page, encoding="utf-8")
    print(f"{args.out} written, {args.out.stat().st_size / 1e6:.1f} MB")
