"""Send every prompt to every tested model and save the answers.

Writes runs/<run_id>/manifest.json and runs/<run_id>/responses.jsonl.
"""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .cache import ResponseCache, request_key
from .config import RunConfig
from .providers import ModelSpec, is_truncated, make_provider
from .questions import Prompt, build_prompts, load_questionnaire, select_seeds
from .variants import load_variants, variant_prompts

VARIANTS_USED = "variants_used.yaml"

SEARCH_OFF_STATEMENT = (
    "All results come from API calls with web search disabled. "
    "They describe what each model knows by itself. They do not describe the same model with "
    "live web search, which can look up current pages."
)


def _git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=5
        ).stdout.strip()
    except Exception:
        return ""


def new_run_id(cfg: RunConfig) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{cfg.run_name}-{stamp}"


def messages_for(cfg: RunConfig, text: str) -> list[dict]:
    msgs = []
    if cfg.system_prompt:
        msgs.append({"role": "system", "content": cfg.system_prompt})
    msgs.append({"role": "user", "content": text})
    return msgs


def call_cached(
    spec: ModelSpec, provider, cache: ResponseCache, messages: list[dict], params: dict, sample: int = 0
) -> dict:
    params = spec.request_params(params)
    key = request_key(spec.provider, spec.model, messages, params, sample)
    hit = cache.get(key)
    if hit is not None:
        return {**hit["response"], "cached": True, "cache_key": key}
    t0 = time.time()
    resp = provider.complete(messages, params)
    resp["latency_s"] = round(time.time() - t0, 3)
    cache.put(key, {"provider": spec.provider, "model": spec.model, "response": resp})
    return {**resp, "cached": False, "cache_key": key}


def write_manifest(cfg: RunConfig, run_dir: Path, run_id: str, qn_hash: str, *, fake: bool, replay: bool) -> dict:
    manifest = {
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "parakh_version": __version__,
        "git_commit": _git_commit(),
        "python": platform.python_version(),
        "fake": fake,
        "replay": replay,
        "search_off": True,
        "search_off_statement": SEARCH_OFF_STATEMENT,
        "config_hash": cfg.config_hash(),
        "testset_hash": qn_hash,
        "languages": cfg.languages,
        "reference_language": cfg.reference_language,
        "also_compare_to": cfg.also_compare_to,
        "samples": cfg.samples,
        "variants": cfg.use_variants,
        "params": cfg.params,
        "models": [m.model_dump(exclude={"api_key_env"}) for m in cfg.models],
        "judges": [j.model_dump(exclude={"api_key_env"}) for j in cfg.judges],
        "judge_warnings": cfg.judge_warnings(),
        "config": cfg.model_dump(),
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def run_models(cfg: RunConfig, *, fake: bool = False, replay: bool = False, run_id: str | None = None) -> Path:
    qn = load_questionnaire(cfg.questionnaire)
    seeds = select_seeds(qn, cfg.seeds)
    prompts = build_prompts(seeds, cfg.run_languages())
    if cfg.use_variants:
        prompts += variant_prompts(load_variants(cfg.variants_path), seeds, cfg.languages)
    run_id = run_id or new_run_id(cfg)
    run_dir = Path(cfg.runs_dir) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    write_manifest(cfg, run_dir, run_id, qn.content_hash(), fake=fake, replay=replay)
    if cfg.use_variants:  # keep the exact variants with the run, since adaptive rounds add to the file
        shutil.copyfile(cfg.variants_path, run_dir / VARIANTS_USED)
    cache = ResponseCache(cfg.cache_path)

    out_path = run_dir / "responses.jsonl"
    with out_path.open("w", encoding="utf-8") as out:
        for spec in cfg.models:
            provider = make_provider(spec, allow_fake=fake, replay=replay)

            def one(job: tuple[Prompt, int]) -> dict:
                p, sample = job
                msgs = messages_for(cfg, p.text)
                rec = {"run_id": run_id, "model_name": spec.name, "model_id": spec.model,
                       **p.model_dump(), "question": p.text, "sample": sample}
                try:
                    rec.update(call_cached(spec, provider, cache, msgs, cfg.params, sample))
                    rec["truncated"] = is_truncated(rec)
                    rec["error"] = None
                except Exception as e:  # keep going, but record the failure loudly
                    rec.update({"text": "", "error": f"{type(e).__name__}: {e}"})
                return rec

            with ThreadPoolExecutor(max_workers=max(1, cfg.concurrency)) as pool:
                results = list(pool.map(one, [(p, s) for p in prompts for s in range(cfg.samples)]))
            errors = [r for r in results if r["error"]]
            for r in results:
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{spec.name}: {len(results) - len(errors)} answers, {len(errors)} errors, "
                  f"{sum(1 for r in results if r.get('truncated'))} truncated")
            if errors and replay:
                raise RuntimeError(f"Replay failed for {spec.name}: {errors[0]['error']}")
            if len(errors) == len(results):
                raise RuntimeError(f"Every call to {spec.name} failed, first error: {errors[0]['error']}")
    return run_dir


def read_jsonl(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
