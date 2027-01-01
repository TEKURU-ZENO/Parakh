"""Command line entry point: `parakh <command>`.

    parakh validate --config configs/round2.yaml
    parakh all      --config configs/round2.yaml [--with-fix] [--fake]
    parakh run      --config configs/round2.yaml [--fake]
    parakh fix      --config configs/round2.yaml --run <run_id> [--fake]
    parakh judge    --config configs/round2.yaml --run <run_id> [--fake]
    parakh analyze  --config configs/round2.yaml --run <run_id>
    parakh attack   --config configs/round2.yaml [--only-failed <run_id>] [--fake]
    parakh gate     --run <run_id | latest> [--max-cer 0.2] [--max-gap 0.1] [--max-truncation 0.02]
    parakh export-csv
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
from .config import GateConfig, RunConfig, fake_config, load_config
from .fix import arm_of, load_corpus, require_corpus, run_fix
from .judge import judge_responses
from .questions import load_questionnaire, select_seeds
from .report import collect_failures, write_report
from .runner import VARIANTS_USED, read_jsonl, run_models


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
    if getattr(args, "with_variants", False):
        cfg.use_variants = True
    if getattr(args, "arms", None):
        cfg.fix.arms = args.arms
    return fake_config(cfg) if getattr(args, "fake", False) else cfg


def _run_dir(cfg: RunConfig, run_id: str) -> Path:
    d = Path(cfg.runs_dir) / run_id
    if not (d / "manifest.json").exists():
        sys.exit(f"No run {run_id} in {cfg.runs_dir}/")
    return d


def _responses(run_dir: Path) -> list[dict]:
    paths = [run_dir / name for name in ("responses.jsonl", "responses_fix.jsonl")]
    return [r for p in paths if p.exists() for r in read_jsonl(p)]


def do_judge(cfg: RunConfig, run_dir: Path, *, fake: bool, replay: bool = False) -> None:
    qn = load_questionnaire(cfg.questionnaire)
    judgments = judge_responses(_responses(run_dir), qn.by_id(), cfg.judges, ResponseCache(cfg.cache_path),
                                fake=fake, replay=replay, concurrency=cfg.concurrency, params=cfg.judge_params)
    with (run_dir / "judgments.jsonl").open("w", encoding="utf-8") as f:
        for j in judgments:
            f.write(j.model_dump_json() + "\n")


def do_analyze(cfg: RunConfig, run_dir: Path) -> dict:
    qn = load_questionnaire(cfg.questionnaire)
    seeds = {s.id: s for s in select_seeds(qn, cfg.seeds)}
    judgments = read_jsonl(run_dir / "judgments.jsonl")
    responses = _responses(run_dir)
    results = analyze(judgments, seeds, judges=[j.name for j in cfg.judges], languages=cfg.languages,
                      ref=cfg.reference_language, resamples=cfg.bootstrap_resamples,
                      random_seed=cfg.random_seed, human_labels=cfg.human_labels,
                      also_compare_to=cfg.also_compare_to, responses=responses)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    write_report(run_dir, manifest, results, collect_failures(judgments, responses, seeds, cfg.judges[0].name))
    print(f"Report written to {run_dir / 'REPORT.md'} and {run_dir / 'results.html'}")
    return results


def cmd_validate(args) -> None:
    cfg = _cfg(args)
    qn = load_questionnaire(cfg.questionnaire)
    seeds = select_seeds(qn, cfg.seeds)
    core = sum(1 for s in seeds if s.core)
    print(f"Test set {qn.content_hash()}: {len(seeds)} seeds selected, {core} core, "
          f"{sum(1 for s in seeds if s.held_out)} held out")
    n = len(seeds) * len(cfg.run_languages()) * cfg.samples
    print(f"Answers per model: {n} ({len(seeds)} seeds x {len(cfg.run_languages())} languages x {cfg.samples} samples), "
          f"{n * len(cfg.models)} in all, each read by {len(cfg.judges)} judges")
    if not load_corpus(cfg.fix.corpus_dir):
        print(f"No passages in {cfg.fix.corpus_dir}/: only the prompt-only arm of the fix can run")
    for w in cfg.judge_warnings():
        print("Warning:", w)
    for m in cfg.all_specs():
        if m.provider != "fake" and m.api_key_env and not os.environ.get(m.api_key_env):
            print(f"Missing key: set {m.api_key_env} for {m.name}")
        if m.provider != "fake" and m.model.strip() in ("", "CHANGE_ME"):
            print(f"Not pinned: {m.name} still has model CHANGE_ME")


def cmd_run(args) -> None:
    print(run_models(_cfg(args), fake=args.fake).name)


def cmd_fix(args) -> None:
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
    if args.with_fix and "grounded" in cfg.fix.arms:
        require_corpus(cfg)  # fail before paying for the main run, not after
    run_dir = run_models(cfg, fake=args.fake)
    if args.with_fix:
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
    now = load_questionnaire(cfg.questionnaire).content_hash()
    if now != manifest["testset_hash"]:
        print(f"Warning: the question bank is now {now}, but this run used {manifest['testset_hash']}")
    if cfg.use_variants:
        cfg.variants_path = str(runs_dir / args.run_id / VARIANTS_USED)
    run_dir = run_models(cfg, fake=fake, replay=not fake, run_id=args.run_id + "-replay")
    fix_path = runs_dir / args.run_id / "responses_fix.jsonl"
    if fix_path.exists():
        used = {arm_of(r["model_name"]) for r in read_jsonl(fix_path)}
        cfg.fix.arms = [a for a in ("prompt", "grounded") if a in used]
        run_fix(cfg, run_dir, fake=fake, replay=not fake)
    do_judge(cfg, run_dir, fake=fake, replay=not fake)
    do_analyze(cfg, run_dir)


def cmd_attack(args) -> None:
    from .attack import run_attack

    run_attack(_cfg(args), fake=args.fake, only_failed=args.only_failed)


def cmd_export_csv(args) -> None:
    from .export import write_csv

    qn = load_questionnaire(load_config(args.config).questionnaire)
    write_csv(qn, args.out)
    print(f"{len(qn.seeds)} seeds written to {args.out}")


def gate_failures(results: dict, gate: GateConfig) -> list[str]:
    """Every threshold the run breaks. A number that is missing counts as broken, never as passed."""
    checks = [("critical error rate", c["model"], c["lang"], c["cer"], gate.max_cer) for c in results["cells"]]
    checks += [(f"gap against {g['vs']}", g["model"], g["lang"], g["gap"], gate.max_gap) for g in results["gaps"]]
    checks += [("truncation rate", t["model"], t["lang"], t["truncation_rate"], gate.max_truncation) for t in results["truncation"]]
    broken = [f"{what} for {model} in {lang}: {'no data' if x is None or x != x else f'{x:.1%}'}, limit {limit:.1%}"
              for what, model, lang, x, limit in checks if x is None or not x <= limit]
    return broken + [f"no {name} in this run" for name in ("cells", "gaps", "truncation") if not results[name]]


def cmd_gate(args) -> None:
    runs = Path(args.runs_dir)
    if args.run == "latest":
        done = [p.parent for p in runs.glob("*/results.json")]
        if not done:
            sys.exit(f"No analysed run in {runs}/")
        run_dir = max(done, key=lambda d: json.loads((d / "manifest.json").read_text(encoding="utf-8"))["created_at"])
    else:
        run_dir = runs / args.run
    if not (run_dir / "results.json").exists():
        sys.exit(f"No results for {run_dir.name}; run `parakh analyze` first")
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    limits = dict(manifest["config"].get("gate") or {})
    limits.update({k: v for k in GateConfig.model_fields if (v := getattr(args, k)) is not None})
    broken = gate_failures(json.loads((run_dir / "results.json").read_text(encoding="utf-8")), GateConfig(**limits))
    print(f"Gate for {run_dir.name}{' (FAKE RUN)' if manifest['fake'] else ''}: {'FAIL' if broken else 'PASS'}")
    for b in broken:
        print(" ", b)
    if broken:
        sys.exit(1)


def main(argv: list[str] | None = None) -> None:
    load_dotenv()
    for stream in (sys.stdout, sys.stderr):  # Windows consoles may not encode Indic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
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
    variants_help = "also ask the usable question variants written by `parakh attack`"
    add("run", cmd_run).add_argument("--with-variants", action="store_true", help=variants_help)
    arms = dict(nargs="+", choices=["prompt", "grounded"], help="fix arms to run (default: those in the config)")
    add("fix", cmd_fix, run=True).add_argument("--arms", **arms)
    add("judge", cmd_judge, run=True)
    add("analyze", cmd_analyze, run=True)
    p_all = add("all", cmd_all)
    p_all.add_argument("--with-fix", action="store_true", help="also run the fix on the held-out seeds")
    p_all.add_argument("--arms", **arms)
    p_all.add_argument("--with-variants", action="store_true", help=variants_help)
    add("attack", cmd_attack).add_argument("--only-failed", metavar="RUN_ID",
                                           help="adaptive round: new variants only for seeds that failed in this run")
    add("export-csv", cmd_export_csv, fake=False).add_argument("--out", default="data/questionnaire_v1.csv")
    p_gate = sub.add_parser("gate", help="exit 1 if a run breaks the error, gap or truncation limits")
    p_gate.add_argument("--run", required=True, help="run id, or latest")
    p_gate.add_argument("--runs-dir", default="runs")
    for name in GateConfig.model_fields:
        p_gate.add_argument("--" + name.replace("_", "-"), type=float, help="share from 0 to 1 (default: from the run's config)")
    p_gate.set_defaults(fn=cmd_gate)
    p_rep = sub.add_parser("replay")
    p_rep.add_argument("run_id")
    p_rep.add_argument("--runs-dir", default="runs")
    p_rep.set_defaults(fn=cmd_replay)

    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
