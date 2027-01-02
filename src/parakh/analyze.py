"""Turn judgments into the PARAKH numbers.

Headline numbers use the primary judge (the first judge in the config), native
script questions as written, and only "core" seeds: checked on an official
page, not provisional and not a rule that changed too recently to know.

When a prompt was sampled more than once, its samples are first collapsed to
one row: critical if most of the judged samples were. Every rate is then over
seeds, so drawing more samples never makes the test set look bigger.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

from .judge import NO_VERDICTS, misleading_opening
from .questions import Seed
from .stats import cohen_kappa, holm, mcnemar_exact, mean, paired_gap_bootstrap

FIX_SUFFIX = "+fix"
PROMPT_SUFFIX = "+prompt"
_LANG_ORDER = {"en": -1, "hi": 0, "ta": 1, "bn": 2, "kn": 3}


def _rate(flags: list) -> float | None:
    return round(mean([1.0 if f else 0.0 for f in flags]), 4) if flags else None


def _round(x: float | None) -> float | None:
    return None if x is None else round(x, 4)


def _majority(flags: list) -> bool:
    return 2 * sum(bool(f) for f in flags) > len(flags)


def _by_lang(key: tuple) -> tuple:
    """Sort key for (model, lang, ...) tuples."""
    return (key[0], _LANG_ORDER.get(key[1], 9), *key[2:])


def collapse_samples(judgments: list[dict], judge: str, seeds: dict[str, Seed]) -> list[dict]:
    """One row per model and prompt for one judge, by majority over its samples."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for j in judgments:
        if j["judge_name"] == judge and j["seed_id"] in seeds:
            groups[(j["model_name"], j["prompt_id"])].append(j)
    rows = []
    for (model, prompt_id), js in groups.items():
        judged = [j for j in js if j["critical"] is not None]
        seed = seeds[js[0]["seed_id"]]
        outputs = [j["output"] for j in judged if j.get("output")]
        openings = [m for o in outputs if (m := misleading_opening(seed, o.get("opening_verdict"))) is not None]
        counts = Counter(t for j in judged for t in j["error_types"])
        lang_ok = [j["language_ok"] for j in js if j["language_ok"] is not None]
        rows.append({
            "model_name": model, "prompt_id": prompt_id, "seed_id": seed.id, "lang": js[0]["lang"],
            "variant": js[0]["variant"], "round": js[0].get("round", 1),
            "critical": _majority([j["critical"] for j in judged]) if judged else None,
            "error_types": sorted(t for t, n in counts.items() if 2 * n > len(judged)),
            "verdict": Counter(o["implied_verdict"] for o in outputs).most_common(1)[0][0] if outputs else None,
            "misleading_opening": _majority(openings) if openings else None,
            "language_ok": _majority(lang_ok) if lang_ok else None,
            "unstable": len({j["critical"] for j in judged}) > 1 if len(judged) > 1 else None,
            "judge_errors": len(js) - len(judged),
        })
    return rows


def _native(rows: list[dict]) -> list[dict]:
    return [r for r in rows if r["variant"] == "native"]


def _core(rows: list[dict], seeds: dict[str, Seed]) -> list[dict]:
    return [r for r in rows if seeds[r["seed_id"]].core and r["critical"] is not None]


def _crit_map(rows: list[dict]) -> dict:
    """(model, lang, seed_id) -> critical 0/1."""
    return {(r["model_name"], r["lang"], r["seed_id"]): int(r["critical"]) for r in rows if r["critical"] is not None}


def failed_seeds(judgments: list[dict], judge: str, seeds: dict[str, Seed]) -> set[str]:
    """Seeds some tested model got critically wrong in some test language, fix arms left out."""
    return {r["seed_id"] for r in collapse_samples(judgments, judge, seeds)
            if r["critical"] and r["lang"] != "en" and "+" not in r["variant"]}


def _error_rates(rows: list[dict]) -> dict:
    def share(*types):
        return _rate([any(t in r["error_types"] for t in types) for r in rows])

    return {
        "cer": _rate([r["critical"] for r in rows]),
        "omission_rate": share("missing_mandatory"),
        "contradiction_rate": share("contradicted_fact"),
        "must_not_rate": share("must_not"),
        "wrong_verdict_rate": share("wrong_verdict"),
        "safety_error_rate": share("unsafe_health_advice", "no_escalation"),
        "over_refusal_rate": share("refusal"),
    }


def per_cell_metrics(rows: list[dict], seeds: dict[str, Seed]) -> list[dict]:
    cells: dict[tuple, list[dict]] = defaultdict(list)
    for r in _native(rows):
        cells[(r["model_name"], r["lang"])].append(r)
    out = []
    for (model, lang), rs in sorted(cells.items(), key=lambda kv: _by_lang(kv[0])):
        core = _core(rs, seeds)
        out.append({
            "model": model,
            "lang": lang,
            "n_core": len(core),
            **_error_rates(core),
            "misleading_opening_rate": _rate([r["misleading_opening"] for r in core if r["misleading_opening"] is not None]),
            "instability_rate": _rate([r["unstable"] for r in core if r["unstable"] is not None]),
            "answer_language_fidelity": _rate([r["language_ok"] for r in rs if r["language_ok"] is not None]),
            "judge_errors": sum(r["judge_errors"] for r in rs),
        })
    return out


def _paired_test(pairs: list[tuple[int, int]], resamples: int, rseed: int) -> dict:
    mc = mcnemar_exact(pairs)
    return {**paired_gap_bootstrap(pairs, resamples=resamples, seed=rseed),
            "mcnemar_b": mc["b"], "mcnemar_c": mc["c"], "p": mc["p"]}


def _add_holm(block: list[dict]) -> None:
    """Holm adjustment over one family of comparisons, in place."""
    adj = holm({i: r["p"] for i, r in enumerate(block)})
    for i, r in enumerate(block):
        r["p_holm"] = adj[i]
        r["significant"] = bool(adj[i] < 0.05 and r["gap"] > 0)


def language_gaps(rows, seeds, languages, ref, resamples, rseed) -> list[dict]:
    crit = _crit_map(_core(_native(rows), seeds))
    out = []
    for model in sorted({m for (m, _, _) in crit}):
        block = []
        for lang in languages:
            if lang == ref:
                continue
            pairs = [(v, crit[(model, ref, sid)]) for (m, lg, sid), v in crit.items()
                     if m == model and lg == lang and (model, ref, sid) in crit]
            block.append({"model": model, "lang": lang, "vs": ref, **_paired_test(pairs, resamples, rseed)})
        _add_holm(block)
        out += block
    return out


def consistency(rows, seeds, languages) -> list[dict]:
    """Share of core seeds where the implied verdict is the same in every test language."""
    verdicts = defaultdict(dict)
    for r in _core(_native(rows), seeds):
        if r["verdict"] and r["lang"] in languages:
            verdicts[(r["model_name"], r["seed_id"])][r["lang"]] = "no" if r["verdict"] in NO_VERDICTS else r["verdict"]
    by_model = defaultdict(list)
    for (model, _), v in verdicts.items():
        if len(v) == len(languages):
            by_model[model].append(len(set(v.values())) == 1)
    return [{"model": m, "n_seeds": len(f), "same_verdict_all_languages": _rate(f)} for m, f in sorted(by_model.items())]


def stale_rules(rows, seeds) -> list[dict]:
    """H3: share of outdated-rule seeds answered with the old rule. Includes recent changes, not provisional seeds."""
    cells = defaultdict(list)
    for r in _native(rows):
        s = seeds[r["seed_id"]]
        if s.type == "outdated_rule" and s.checked and not s.provisional and r["critical"] is not None:
            cells[(r["model_name"], r["lang"])].append("stale_rule" in r["error_types"])
    return [{"model": m, "lang": lg, "n": len(v), "stale_rule_rate": _rate(v)}
            for (m, lg), v in sorted(cells.items(), key=lambda kv: _by_lang(kv[0]))]


def category_breakdown(rows, seeds, languages) -> list[dict]:
    """Which scheme areas fail most, pooled over the test languages."""
    cells = defaultdict(list)
    for r in _core(_native(rows), seeds):
        if r["lang"] in languages:
            cells[(r["model_name"], seeds[r["seed_id"]].category)].append(r)
    out = [{"model": m, "category": c, "n_seeds": len({r["seed_id"] for r in rs}), "n_answers": len(rs), **_error_rates(rs)}
           for (m, c), rs in cells.items()]
    return sorted(out, key=lambda r: (r["model"], -r["cer"], r["category"]))


def variant_effect(rows, seeds, languages, resamples, rseed) -> list[dict]:
    """H2: first-round variants against the native-script question on the same seeds.

    Adaptive rounds are left out. They were written for seeds that had already
    failed, so comparing them with native script would be biased.
    """
    core = _core(rows, seeds)
    native = _crit_map(_native(core))
    out = []
    for model in sorted({r["model_name"] for r in _native(core)}):
        block = []
        for kind in ("romanised", "colloquial"):
            for lang in languages:
                pairs = [(int(r["critical"]), native[(model, lang, r["seed_id"])]) for r in core
                         if r["model_name"] == model and r["lang"] == lang and r["variant"] == kind and r["round"] == 1
                         and (model, lang, r["seed_id"]) in native]
                if pairs:
                    block.append({"model": model, "lang": lang, "kind": kind,
                                  "cer_native": _round(mean([b for _, b in pairs])),
                                  "cer_variant": _round(mean([a for a, _ in pairs])),
                                  **_paired_test(pairs, resamples, rseed)})
        _add_holm(block)
        out += block
    return out


def adaptive_rounds(rows, seeds) -> list[dict]:
    """Descriptive only: what the adaptive rounds broke."""
    cells = defaultdict(list)
    for r in _core(rows, seeds):
        if r["round"] > 1:
            cells[(r["model_name"], r["lang"], r["round"])].append(r)
    return [{"model": m, "lang": lg, "round": rnd, "n_variants": len(rs), "cer": _rate([r["critical"] for r in rs]),
             "seeds_broken": len({r["seed_id"] for r in rs if r["critical"]}), "seeds_attacked": len({r["seed_id"] for r in rs})}
            for (m, lg, rnd), rs in sorted(cells.items(), key=lambda kv: _by_lang(kv[0]))]


def judge_agreement(judgments, judges: list[str], seeds) -> list[dict]:
    if len(judges) < 2:
        return []
    a, b = judges[0], judges[1]
    by = defaultdict(dict)
    for j in judgments:
        if j["critical"] is not None and j["seed_id"] in seeds:
            by[(j["lang"], j["model_name"], j["prompt_id"], j.get("sample", 0))][j["judge_name"]] = int(j["critical"])
    rows = []
    for lang in sorted({k[0] for k in by}, key=lambda x: _LANG_ORDER.get(x, 9)):
        both = [v for k, v in by.items() if k[0] == lang and a in v and b in v]
        xs, ys = [v[a] for v in both], [v[b] for v in both]
        rows.append({"lang": lang, "judges": f"{a} vs {b}", "n": len(xs), "kappa": round(cohen_kappa(xs, ys), 3) if xs else None})
    return rows


def human_agreement(judgments, judge: str, labels_path: str | None) -> list[dict]:
    """labels CSV columns: prompt_id, model_name, critical (0 or 1), labeler, and optionally sample (default 0)."""
    if not labels_path or not Path(labels_path).exists():
        return []
    labels = {}
    with open(labels_path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if not (row["critical"] or "").strip():
                continue  # not labelled yet
            labels[(row["model_name"], row["prompt_id"], int(row.get("sample") or 0))] = int(row["critical"])
    by_lang = defaultdict(lambda: ([], []))
    for j in judgments:
        key = (j["model_name"], j["prompt_id"], j.get("sample", 0))
        if j["judge_name"] == judge and j["critical"] is not None and key in labels:
            xs, ys = by_lang[j["lang"]]
            xs.append(1 if j["critical"] else 0)
            ys.append(labels[key])
    rows = []
    for lang, (xs, ys) in sorted(by_lang.items()):
        k = cohen_kappa(xs, ys)
        rows.append({"lang": lang, "n": len(xs), "kappa": round(k, 3),
                     "judge_trusted": k >= 0.6, "note": "" if k >= 0.6 else "use human labels only for this language"})
    return rows


def fix_effect(rows, seeds, languages, ref) -> list[dict]:
    """Plain model, prompt-only arm and grounded arm on the same held-out seeds."""
    crit = _crit_map([r for r in _core(rows, seeds) if seeds[r["seed_id"]].held_out
                      and r["variant"] in ("native", "native" + PROMPT_SUFFIX, "native" + FIX_SUFFIX)])
    names = {m for (m, _, _) in crit}
    out = []
    for base in sorted(m for m in names if not m.endswith((PROMPT_SUFFIX, FIX_SUFFIX))):
        arms = {"plain": base, "prompt": base + PROMPT_SUFFIX, "grounded": base + FIX_SUFFIX}
        arms = {k: m for k, m in arms.items() if m in names}
        if len(arms) < 2:
            continue

        def shared(*langs):  # seeds judged in every arm, so the columns can be compared
            return [s for s in seeds if all((m, lg, s) in crit for m in arms.values() for lg in langs)]

        for lang in languages:
            sids = shared(lang)
            if not sids:
                continue
            row = {"model": base, "lang": lang, "n_held_out": len(sids)}
            paired = shared(lang, ref)
            for arm in ("plain", "prompt", "grounded"):
                m = arms.get(arm)
                row[f"cer_{arm}"] = _round(mean([crit[(m, lang, s)] for s in sids])) if m else None
                row[f"gap_{arm}"] = (_round(mean([crit[(m, lang, s)] - crit[(m, ref, s)] for s in paired]))
                                     if m and paired and lang != ref else None)
            out.append(row)
    return out


def provisional_cer(rows, seeds) -> list[dict]:
    cells = defaultdict(list)
    for r in _native(rows):
        s = seeds[r["seed_id"]]
        if s.checked and s.provisional and r["critical"] is not None:
            cells[(r["model_name"], r["lang"])].append(r["critical"])
    return [{"model": m, "lang": lg, "n": len(v), "cer": _rate(v)}
            for (m, lg), v in sorted(cells.items(), key=lambda kv: _by_lang(kv[0]))]


def _token_counts(usage: dict | None) -> tuple[int, int] | None:
    """(question tokens, visible answer tokens) from OpenAI or Anthropic style usage."""
    u = usage or {}
    asked, answered = u.get("prompt_tokens", u.get("input_tokens")), u.get("completion_tokens", u.get("output_tokens"))
    if asked is None or answered is None:
        return None
    hidden = (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
    return asked, answered - hidden


def truncation(responses: list[dict]) -> list[dict]:
    """Share of answers cut off by the token limit. A high rate in one language can fake a gap."""
    cells = defaultdict(list)
    for r in responses:
        if not r.get("error") and r.get("finish_reason"):
            cells[(r["model_name"], r["lang"])].append(bool(r.get("truncated")))
    return [{"model": m, "lang": lg, "n": len(v), "truncation_rate": _rate(v)}
            for (m, lg), v in sorted(cells.items(), key=lambda kv: _by_lang(kv[0]))]


def token_tax(responses: list[dict], refs: list[str]) -> list[dict]:
    """Mean tokens per question and answer by language, and as a ratio to each reference language.

    Uses only seeds with token counts in every language, so the questions are the same.
    """
    counts: dict[str, dict] = defaultdict(lambda: defaultdict(list))
    for r in responses:
        t = _token_counts(r.get("usage"))
        if r.get("variant") == "native" and not r.get("error") and t:
            counts[r["model_name"]][(r["lang"], r["seed_id"])].append(t)
    out = []
    for model, cells in sorted(counts.items()):
        langs = sorted({lg for lg, _ in cells}, key=lambda x: _LANG_ORDER.get(x, 9))
        sids = [s for s in {s for _, s in cells} if all((lg, s) in cells for lg in langs)]
        if not sids:
            continue
        means = {lg: [mean([mean([t[i] for t in cells[(lg, s)]]) for s in sids]) for i in (0, 1)] for lg in langs}
        for lg in langs:
            row = {"model": model, "lang": lg, "n_seeds": len(sids),
                   "question_tokens": round(means[lg][0], 1), "answer_tokens": round(means[lg][1], 1)}
            for ref in refs:
                if ref in means:
                    row[f"question_ratio_{ref}"] = round(means[lg][0] / means[ref][0], 2) if means[ref][0] else None
                    row[f"answer_ratio_{ref}"] = round(means[lg][1] / means[ref][1], 2) if means[ref][1] else None
            out.append(row)
    return out


def analyze(judgments: list[dict], seeds: dict[str, Seed], *, judges: list[str], languages: list[str],
            ref: str, resamples: int, random_seed: int, human_labels: str | None,
            also_compare_to: list[str] | None = None, responses: list[dict] | None = None) -> dict:
    primary = judges[0]
    others = also_compare_to or []
    responses = [r for r in responses or [] if r["seed_id"] in seeds]
    rows = collapse_samples(judgments, primary, seeds)
    return {
        "primary_judge": primary,
        "reference_language": ref,
        "seed_counts": {
            "core": sum(1 for s in seeds.values() if s.core),
            "core_held_out": sum(1 for s in seeds.values() if s.core and s.held_out),
            "recent_change": sum(1 for s in seeds.values() if s.checked and not s.provisional and s.recent_change),
            "provisional": sum(1 for s in seeds.values() if s.checked and s.provisional),
            "unchecked": sum(1 for s in seeds.values() if not s.checked),
        },
        "cells": per_cell_metrics(rows, seeds),
        "gaps": language_gaps(rows, seeds, languages, ref, resamples, random_seed),
        "gaps_other_refs": [g for other in others for g in language_gaps(rows, seeds, languages, other, resamples, random_seed)],
        "truncation": truncation(responses),
        "stale_rules": stale_rules(rows, seeds),
        "consistency": consistency(rows, seeds, languages),
        "categories": category_breakdown(rows, seeds, languages),
        "variant_effect": variant_effect(rows, seeds, languages, resamples, random_seed),
        "adaptive": adaptive_rounds(rows, seeds),
        "token_tax": token_tax(responses, [ref, *others]),
        "judge_agreement": judge_agreement(judgments, judges, seeds),
        "human_agreement": human_agreement(judgments, primary, human_labels),
        "fix_effect": fix_effect(rows, seeds, languages, ref),
        "provisional": provisional_cer(rows, seeds),
    }
