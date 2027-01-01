"""Command line entry point: `parakh <command>`.

    parakh validate --config configs/round2.yaml
    parakh all      --config configs/round2.yaml [--with-fix] [--fake]
    parakh run      --config configs/round2.yaml [--fake]
    parakh fix      --config configs/round2.yaml --run <run_id> [--fake]
    parakh judge    --config configs/round2.yaml --run <run_id> [--fake]
    parakh analyze  --config configs/round2.yaml --run <run_id>
    parakh replay   <run_id>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .analyze import analyze
from .cache import ResponseCache
from .config import RunConfig, fake_config, load_config
from .judge import judge_responses
from .questions import load_questionnaire, select_seeds
from .report import write_report
from .runner import read_jsonl, run_models


def load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _cfg(args) -> RunConfig:
    cfg = load_config(args.config)
    return fake_config(cfg) if getattr(args, "fake", False) else cfg


def _run_dir(cfg: RunConfig, run_id: str) -> Path:
    d = Path(cfg.runs_dir) / run_id
    if not (d / "manifest.json").exists():
        sys.exit(f"No run {run_id} in {cfg.runs_dir}/")
    return d


def do_judge(cfg: RunConfig, run_dir: Path, *, fake: bool, replay: bool = False) -> None:
    qn = load_questionnaire(cfg.questionnaire)
    responses = []
    for name in ("responses.jsonl", "responses_fix.jsonl"):
        if (run_dir / name).exists():
            responses += read_jsonl(run_dir / name)
    judgments = judge_responses(responses, qn.by_id(), cfg.judges, ResponseCache(cfg.cache_path),
                                fake=fake, replay=replay, concurrency=cfg.concurrency)
    with (run_dir / "judgments.jsonl").open("w", encoding="utf-8") as f:
        for j in judgments:
            f.write(j.model_dump_json() + "\n")


def do_analyze(cfg: RunConfig, run_dir: Path) -> dict:
    qn = load_questionnaire(cfg.questionnaire)
    seeds = {s.id: s for s in select_seeds(qn, cfg.seeds)}
    judgments = read_jsonl(run_dir / "judgments.jsonl")
    results = analyze(judgments, seeds, judges=[j.name for j in cfg.judges], languages=cfg.languages,
                      ref=cfg.reference_language, resamples=cfg.bootstrap_resamples,
                      random_seed=cfg.random_seed, human_labels=cfg.human_labels)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    write_report(run_dir, manifest, results)
    print(f"Report written to {run_dir / 'REPORT.md'} and {run_dir / 'results.html'}")
    return results


def cmd_validate(args) -> None:
    cfg = _cfg(args)
    qn = load_questionnaire(cfg.questionnaire)
    seeds = select_seeds(qn, cfg.seeds)
    core = sum(1 for s in seeds if s.core)
    print(f"Test set {qn.content_hash()}: {len(seeds)} seeds selected, {core} core, "
          f"{sum(1 for s in seeds if s.held_out)} held out")
    print(f"Prompts per model: {len(seeds) * len(cfg.languages)}")
    for w in cfg.judge_warnings():
        print("Warning:", w)
    for m in cfg.models + cfg.judges:
        if m.provider != "fake" and m.api_key_env and not os.environ.get(m.api_key_env):
            print(f"Missing key: set {m.api_key_env} for {m.name}")
        if m.provider != "fake" and m.model.strip() in ("", "CHANGE_ME"):
            print(f"Not pinned: {m.name} still has model CHANGE_ME")


def cmd_run(args) -> None:
    print(run_models(_cfg(args), fake=args.fake).name)


def cmd_fix(args) -> None:
    from .fix import run_fix

    cfg = _cfg(args)
    run_fix(cfg, _run_dir(cfg, args.run), fake=args.fake)


def cmd_judge(args) -> None:
    cfg = _cfg(args)
    do_judge(cfg, _run_dir(cfg, args.run), fake=args.fake)


def cmd_analyze(args) -> None:
    cfg = _cfg(args)
    do_analyze(cfg, _run_dir(cfg, args.run))


def cmd_all(args) -> None:
    cfg = _cfg(args)
    run_dir = run_models(cfg, fake=args.fake)
    if args.with_fix:
        from .fix import run_fix

        run_fix(cfg, run_dir, fake=args.fake)
    do_judge(cfg, run_dir, fake=args.fake)
    do_analyze(cfg, run_dir)
    print(f"Run id: {run_dir.name}")


def cmd_replay(args) -> None:
    """Rebuild a run from the cache only. Any cache miss stops the replay."""
    runs_dir = Path(args.runs_dir)
    manifest = json.loads((runs_dir / args.run_id / "manifest.json").read_text(encoding="utf-8"))
    cfg = RunConfig(**manifest["config"])
    fake = manifest.get("fake", False)
    run_dir = run_models(cfg, fake=fake, replay=not fake, run_id=args.run_id + "-replay")
    if (runs_dir / args.run_id / "responses_fix.jsonl").exists():
        from .fix import run_fix

        run_fix(cfg, run_dir, fake=fake, replay=not fake)
    do_judge(cfg, run_dir, fake=fake, replay=not fake)
    do_analyze(cfg, run_dir)


def main(argv: list[str] | None = None) -> None:
    load_dotenv()
    ap = argparse.ArgumentParser(prog="parakh", description="PARAKH multilingual scheme-answer test harness")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, run=False, fake=True):
        p = sub.add_parser(name)
        p.add_argument("--config", default="configs/round2.yaml")
        if run:
            p.add_argument("--run", required=True, help="run id under runs/")
        if fake:
            p.add_argument("--fake", action="store_true", help="use fake models and judges (pipeline test only)")
        p.set_defaults(fn=fn)
        return p

    add("validate", cmd_validate)
    add("run", cmd_run)
    add("fix", cmd_fix, run=True)
    add("judge", cmd_judge, run=True)
    add("analyze", cmd_analyze, run=True)
    p_all = add("all", cmd_all)
    p_all.add_argument("--with-fix", action="store_true", help="also run the fix on the held-out seeds")
    p_rep = sub.add_parser("replay")
    p_rep.add_argument("run_id")
    p_rep.add_argument("--runs-dir", default="runs")
    p_rep.set_defaults(fn=cmd_replay)

    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
