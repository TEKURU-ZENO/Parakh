"""The attacker: rewrite seed questions the way people really type them.

Round 1 writes one romanised and one colloquial variant per core seed and
language. Each variant is translated back to English by the attacker and the
primary judge checks that it still asks the same thing; only variants that pass
are used. `--only-failed <run_id>` adds adaptive rounds for seeds that some
language already got wrong in that run.

Existing entries are never overwritten, so reviewers' edits are safe.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from .analyze import failed_seeds
from .cache import ResponseCache
from .config import RunConfig
from .judge import detect_script
from .providers import is_truncated, make_provider
from .questions import LANGUAGE_NAMES, load_questionnaire, select_seeds
from .runner import call_cached, read_jsonl
from .variants import KINDS, Variant, VariantFile, load_variants, save_variants

_STYLE = {
    "romanised": "Write it in {lang} but in Latin letters, the way people type {lang} on a phone without a {lang} "
                 "keyboard. Do not translate it into English. Scheme names stay as they are.",
    "colloquial": "Write it in {lang} script the way a woman with little schooling would say it aloud: short, everyday "
                  "spoken words, common English words mixed in where people really use them, no formal or official terms.",
}
_RULES = ("Keep the meaning exactly the same: the same scheme, people, ages, numbers, place and question. "
          "Add no facts, hints or answer. Reply with the rewritten question only.")


def _attack_prompt(kind: str, lang: str, question: str, earlier: list[str]) -> str:
    prompt = f"Rewrite this {lang} question. {_STYLE[kind].format(lang=lang)}\n{_RULES}\n\nQUESTION\n{question}"
    if earlier:
        prompt += "\n\nThese versions exist already. Write one worded clearly differently.\n" + "\n".join(f"- {t}" for t in earlier)
    return prompt


def _check_prompt(original_en: str, back: str) -> str:
    return ("Do these two questions ask the same thing, so that one answer would be right for both? "
            "Check the scheme, people, ages, numbers, place and what is asked. Ignore style and spelling.\n\n"
            f"A: {original_en}\nB: {back}\n\n"
            'Reply with one JSON object only: {"same_meaning": true or false, "difference": "<empty, or what changed>"}')


def _parse_check(text: str) -> tuple[bool, str]:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    data = json.loads(m.group(0)) if m else {}
    if not isinstance(data.get("same_meaning"), bool):
        raise ValueError(f"meaning check returned no usable JSON: {text[:200]}")
    return data["same_meaning"], str(data.get("difference") or "")


def run_attack(cfg: RunConfig, *, fake: bool = False, only_failed: str | None = None) -> Path:
    if cfg.attacker is None:
        raise RuntimeError("Config has no attacker; add one to use `parakh attack`")
    qn = load_questionnaire(cfg.questionnaire)
    seeds = [s for s in select_seeds(qn, cfg.seeds) if s.core]
    path = Path(cfg.variants_path)
    vf = load_variants(path) if path.exists() else VariantFile()
    done: dict[tuple[str, str, str], list[Variant]] = {}
    for v in vf.variants:
        done.setdefault((v.seed_id, v.lang, v.kind), []).append(v)

    if only_failed:
        judgments = read_jsonl(Path(cfg.runs_dir) / only_failed / "judgments.jsonl")
        failed = failed_seeds(judgments, cfg.judges[0].name, qn.by_id())
        seeds = [s for s in seeds if s.id in failed]
        print(f"{len(seeds)} core seeds failed in some language in {only_failed}")

    jobs = []
    for s in seeds:
        for lang in cfg.languages:
            for kind in KINDS:
                earlier = done.get((s.id, lang, kind), [])
                if only_failed:
                    jobs.append((s, lang, kind, max([1, *(v.round for v in earlier)]) + 1, earlier))
                elif not any(v.round == 1 for v in earlier):
                    jobs.append((s, lang, kind, 1, earlier))

    attacker, checker = cfg.attacker, cfg.judges[0]
    cache = ResponseCache(cfg.cache_path)
    attack_model = make_provider(attacker, allow_fake=fake)
    check_model = make_provider(checker, allow_fake=fake)

    def ask(spec, provider, prompt: str, params: dict) -> str:
        resp = call_cached(spec, provider, cache, [{"role": "user", "content": prompt}], params)
        if is_truncated(resp):
            raise RuntimeError(f"{spec.name} hit the token limit")
        return resp["text"].strip()

    def one(job) -> Variant | str:
        s, lang, kind, rnd, earlier = job
        name, original = LANGUAGE_NAMES[lang], s.q[lang]
        if fake:
            return Variant(seed_id=s.id, lang=lang, kind=kind, round=rnd, original=original, meaning_ok=True,
                           text=f"[FAKE {kind} {rnd}] {original}", back_translation="FAKE", meaning_note="FAKE")
        try:
            text = ask(attacker, attack_model, _attack_prompt(kind, name, original, [v.text for v in earlier]), cfg.params)
            back = ask(attacker, attack_model, "Translate this question into English, keeping every detail exactly as "
                       f"written. Reply with the translation only.\n\n{text}", cfg.params)
            ok, note = _parse_check(ask(checker, check_model, _check_prompt(s.q["en"], back), cfg.judge_params))
            if detect_script(text) != ("latin" if kind == "romanised" else lang):
                ok, note = False, f"wrong script for {kind}. {note}".strip()
            return Variant(seed_id=s.id, lang=lang, kind=kind, round=rnd, original=original, text=text,
                           back_translation=back, meaning_ok=ok, meaning_note=note)
        except Exception as e:
            return f"{s.id}:{lang}:{kind}: {type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=max(1, cfg.concurrency)) as pool:
        results = list(pool.map(one, jobs))
    new = [r for r in results if isinstance(r, Variant)]
    errors = [r for r in results if isinstance(r, str)]
    if jobs and not new:
        raise RuntimeError(f"Every attack call failed, first error: {errors[0]}")
    vf.variants += new
    vf.meta = {**vf.meta, "testset_hash": qn.content_hash(), "attacker": attacker.model, "meaning_checker": checker.model,
               "updated": date.today().isoformat(), "fake": fake}
    save_variants(path, vf)
    print(f"{len(new)} variants written to {path}: {sum(v.usable for v in new)} keep the meaning, "
          f"{sum(not v.usable for v in new)} do not and will not be used, {len(errors)} errors")
    for e in errors[:5]:
        print("  ", e)
    if errors:
        print("Run the same command again to retry the errors.")
    return path
