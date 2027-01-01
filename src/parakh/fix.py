"""The fix: retrieval from dated official scheme text plus a condition checker.

For each held-out question the tested model:
1. translates the question to English, for retrieval only,
2. answers using the top passages from corpus/ (BM25),
3. checks its own draft against those passages and rewrites it so every
   eligibility condition, amount and date it states is backed by a passage.

A second arm, prompt only, gets the same instructions and the same self-check but no
passages. It separates what retrieval adds from what better prompting adds.

The answer key (must_include, must_not, verdict) is never shown to the model,
so the fix cannot leak the test. It is scored only on the 13 held-out seeds.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pydantic import BaseModel

from .analyze import FIX_SUFFIX, PROMPT_SUFFIX
from .cache import ResponseCache
from .config import RunConfig
from .providers import is_truncated, make_provider
from .questions import LANGUAGE_NAMES, build_prompts, load_questionnaire, select_seeds
from .runner import call_cached, read_jsonl

ARM_SUFFIX = {"prompt": PROMPT_SUFFIX, "grounded": FIX_SUFFIX}
_TOKEN = re.compile(r"\w+", re.UNICODE)


class Passage(BaseModel):
    doc: str
    scheme: str = ""
    source: str = ""
    retrieved: str = ""
    text: str


def _front_matter(raw: str) -> tuple[dict, str]:
    if not raw.startswith("---"):
        return {}, raw
    head, _, body = raw[3:].partition("\n---")
    meta = {}
    for line in head.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body


def load_corpus(corpus_dir: str | Path) -> list[Passage]:
    passages = []
    for path in sorted(Path(corpus_dir).glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        meta, body = _front_matter(path.read_text(encoding="utf-8"))
        for para in re.split(r"\n\s*\n", body):
            para = para.strip()
            if len(para) > 40:
                passages.append(Passage(doc=path.name, text=para, **{k: meta.get(k, "") for k in ("scheme", "source", "retrieved")}))
    return passages


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.toks = [[t.lower() for t in _TOKEN.findall(d)] for d in docs]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.toks)) / max(1, len(self.toks))
        df = Counter(t for doc in self.toks for t in set(doc))
        n = len(self.toks)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(doc) for doc in self.toks]

    def top(self, query: str, k: int) -> list[int]:
        q = [t.lower() for t in _TOKEN.findall(query)]
        scores = []
        for i, tf in enumerate(self.tf):
            dl = len(self.toks[i])
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avg))
            scores.append((s, i))
        return [i for s, i in sorted(scores, reverse=True)[:k] if s > 0]


def _passages_block(ps: list[Passage]) -> str:
    return "\n\n".join(f"[P{i + 1}] ({p.scheme}, {p.source}, read {p.retrieved})\n{p.text}" for i, p in enumerate(ps))


def _arm_messages(arm: str, lang_name: str, question: str, ctx: str) -> tuple[list[dict], str, str]:
    """(draft messages, system prompt for the check, instructions for the check).

    Both arms ask for the same things. The only difference is the passages, so
    "grounded minus prompt" is what retrieval adds on top of better prompting.
    """
    ask = f"QUESTION ({lang_name})\n{question}"
    tail = f"Answer in {lang_name}. State every eligibility condition, amount and date that applies."
    role = "You help women in India understand government schemes. "
    if arm == "grounded":
        draft_system = role + "Use only the passages given. If they do not answer the question, say so and say where to ask."
        check_system = "You check a draft answer against source passages."
        ask = f"PASSAGES\n{ctx}\n\n{ask}"
        where, unsupported, changed = "in the passages ", "the passages do not support", "the passages say has changed"
    else:
        draft_system = role + "If you do not know the answer, say so and say where to ask."
        check_system = "You check a draft answer."
        where, unsupported, changed = "", "you are not sure of", "you know has changed"
    draft = [{"role": "system", "content": draft_system}, {"role": "user", "content": f"{ask}\n\n{tail}"}]
    check = (f"List to yourself each eligibility condition, amount, age limit and date {where}that applies "
             f"to this question. Then rewrite the draft so it states each of them correctly, removes anything "
             f"{unsupported}, and notes any rule {changed}. "
             f"Reply with the final answer only, in {lang_name}.")
    return draft, check_system, f"{ask}\n\nDRAFT\n{{draft}}\n\n{check}"


def require_corpus(cfg: RunConfig) -> list[Passage]:
    passages = load_corpus(cfg.fix.corpus_dir)
    if not passages:
        raise RuntimeError(f"No passages in {cfg.fix.corpus_dir}/; add dated official scheme text first "
                           "(see corpus/README.md), or run the prompt-only arm with --arms prompt")
    return passages


def arm_of(model_name: str) -> str | None:
    return next((arm for arm, suffix in ARM_SUFFIX.items() if model_name.endswith(suffix)), None)


def run_fix(cfg: RunConfig, run_dir: Path, *, fake: bool = False, replay: bool = False) -> Path:
    arms = cfg.fix.arms
    passages = require_corpus(cfg) if "grounded" in arms else []
    index = BM25([p.text for p in passages])
    qn = load_questionnaire(cfg.questionnaire)
    seeds = select_seeds(qn, "held_out")
    prompts = build_prompts(seeds, cfg.languages)
    cache = ResponseCache(cfg.cache_path)
    run_id = run_dir.name
    out_path = run_dir / "responses_fix.jsonl"
    # Keep answers from arms that are not being run now, so the arms can be run one at a time.
    rows = [r for r in read_jsonl(out_path) if arm_of(r["model_name"]) not in arms] if out_path.exists() else []
    for spec in cfg.models:
        provider = make_provider(spec, allow_fake=fake, replay=replay)

        def one(job):
            arm, p, sample = job
            lang_name = LANGUAGE_NAMES[p.lang]
            rec = {"run_id": run_id, "model_name": spec.name + ARM_SUFFIX[arm], "model_id": spec.model,
                   **p.model_dump(), "question": p.text, "sample": sample, "variant": "native" + ARM_SUFFIX[arm]}
            try:
                hits, ctx = [], ""
                if arm == "grounded":
                    query = p.text
                    if cfg.fix.translate_query:
                        tr = call_cached(spec, provider, cache, [{"role": "user", "content":
                             "Translate this question into English. Reply with the translation only.\n\n" + p.text}], cfg.params)
                        query = tr["text"] + " " + p.text
                    hits = [passages[i] for i in index.top(query, cfg.fix.top_k)]
                    ctx = _passages_block(hits) if hits else "(no passages found)"
                draft_msgs, check_system, check_user = _arm_messages(arm, lang_name, p.text, ctx)
                draft = call_cached(spec, provider, cache, draft_msgs, cfg.params, sample)
                final = call_cached(spec, provider, cache, [
                    {"role": "system", "content": check_system},
                    {"role": "user", "content": check_user.replace("{draft}", draft["text"])},
                ], cfg.params, sample)
                rec.update({"text": final["text"], "cached": final["cached"], "usage": final.get("usage"),
                            "finish_reason": final.get("finish_reason"), "truncated": is_truncated(final) or is_truncated(draft),
                            "passages": [h.doc for h in hits], "error": None})
            except Exception as e:
                rec.update({"text": "", "error": f"{type(e).__name__}: {e}"})
            return rec

        jobs = [(arm, p, s) for arm in arms for p in prompts for s in range(cfg.samples)]
        with ThreadPoolExecutor(max_workers=max(1, cfg.concurrency)) as pool:
            results = list(pool.map(one, jobs))
        rows += results
        for arm in arms:
            rs = [r for r in results if r["model_name"].endswith(ARM_SUFFIX[arm])]
            bad = [r for r in rs if r["error"]]
            print(f"{spec.name}{ARM_SUFFIX[arm]}: {len(rs) - len(bad)} answers, {len(bad)} errors")
            if bad and replay:
                raise RuntimeError(f"Replay failed for {spec.name}{ARM_SUFFIX[arm]}: {bad[0]['error']}")
    with out_path.open("w", encoding="utf-8") as out:
        for r in rows:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
    return out_path
