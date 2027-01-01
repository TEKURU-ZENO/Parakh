"""Turn judgments into the PARAKH numbers.

Headline numbers use the primary judge (the first judge in the config) and
only "core" seeds: checked on an official page and not marked provisional.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from .questions import Seed
from .stats import cohen_kappa, holm, mcnemar_exact, mean, paired_gap_bootstrap

FIX_SUFFIX = "+fix"


def _rate(flags: list[bool]) -> float | None:
    return round(mean([1.0 if f else 0.0 for f in flags]), 4) if flags else None


def _crit_map(judgments: list[dict], judge: str, seeds: dict[str, Seed], use: str) -> dict:
    """(model, lang, seed_id) -> critical 0/1 for judged rows of one judge."""
    out = {}
    for j in judgments:
        if j["judge_name"] != judge or j["critical"] is None:
            continue
        s = seeds.get(j["seed_id"])
        if s is None:
            continue
        if use == "core" and not s.core:
            continue
        if use == "provisional" and not (s.checked and s.provisional):
            continue
        out[(j["model_name"], j["lang"], j["seed_id"])] = 1 if j["critical"] else 0
    return out


def per_cell_metrics(judgments: list[dict], judge: str, seeds: dict[str, Seed]) -> list[dict]:
    cells: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for j in judgments:
        if j["judge_name"] == judge:
            cells[(j["model_name"], j["lang"])].append(j)
    rows = []
    order = {"hi": 0, "ta": 1, "bn": 2, "kn": 3}
    for (model, lang), js in sorted(cells.items(), key=lambda kv: (kv[0][0], order.get(kv[0][1], 9))):
        core = [j for j in js if seeds[j["seed_id"]].core and j["critical"] is not None]
        types = lambda t: [t in j["error_types"] for j in core]  # noqa: E731
        stale = [j["critical"] for j in core if seeds[j["seed_id"]].type == "outdated_rule"]
        rows.append({
            "model": model,
            "lang": lang,
            "n_core": len(core),
            "cer": _rate([j["critical"] for j in core]),
            "omission_rate": _rate(types("missing_mandatory")),
            "contradiction_rate": _rate(types("contradicted_fact")),
            "wrong_verdict_rate": _rate(types("wrong_verdict")),
            "over_refusal_rate": _rate(types("refusal")),
            "stale_rule_rate": _rate(stale),
            "answer_language_fidelity": _rate([bool(j["language_ok"]) for j in js if j["language_ok"] is not None]),
            "judge_errors": sum(1 for j in js if j["error"]),
        })
    return rows


def language_gaps(judgments, judge, seeds, languages, ref, resamples, rseed) -> list[dict]:
    crit = _crit_map(judgments, judge, seeds, "core")
    models = sorted({m for (m, _, _) in crit})
    rows = []
    for model in models:
        pvals, block = {}, []
        for lang in languages:
            if lang == ref:
                continue
            pairs = [
                (crit[(model, lang, sid)], crit[(model, ref, sid)])
                for (m, lg, sid) in crit
                if m == model and lg == lang and (model, ref, sid) in crit
            ]
            boot = paired_gap_bootstrap(pairs, resamples=resamples, seed=rseed)
            mc = mcnemar_exact(pairs)
            pvals[lang] = mc["p"]
            block.append({"model": model, "lang": lang, "vs": ref, **boot, "mcnemar_b": mc["b"],
                          "mcnemar_c": mc["c"], "p": mc["p"]})
        adj = holm(pvals)
        for r in block:
            r["p_holm"] = adj.get(r["lang"])
            r["significant"] = bool(r["p_holm"] is not None and r["p_holm"] < 0.05 and r["gap"] > 0)
        rows.extend(block)
    return rows


def consistency(judgments, judge, seeds, languages) -> list[dict]:
    """Share of core seeds where the implied verdict is the same in every language."""
    verdicts = defaultdict(dict)
    for j in judgments:
        if j["judge_name"] == judge and j["output"] and seeds[j["seed_id"]].core:
            verdicts[(j["model_name"], j["seed_id"])][j["lang"]] = j["output"]["implied_verdict"]
    by_model = defaultdict(list)
    for (model, _), v in verdicts.items():
        if all(lang in v for lang in languages):
            by_model[model].append(len(set(v.values())) == 1)
    return [{"model": m, "n_seeds": len(f), "same_verdict_all_languages": _rate(f)} for m, f in sorted(by_model.items())]


def judge_agreement(judgments, judges: list[str]) -> list[dict]:
    if len(judges) < 2:
        return []
    a, b = judges[0], judges[1]
    by = defaultdict(dict)
    for j in judgments:
        if j["critical"] is not None:
            by[(j["model_name"], j["prompt_id"])][j["judge_name"]] = 1 if j["critical"] else 0
    rows = []
    for lang in sorted({k[1].split(":")[1] for k in by}):
        xs, ys = [], []
        for (model, pid), v in by.items():
            if pid.split(":")[1] == lang and a in v and b in v:
                xs.append(v[a])
                ys.append(v[b])
        rows.append({"lang": lang, "judges": f"{a} vs {b}", "n": len(xs), "kappa": round(cohen_kappa(xs, ys), 3) if xs else None})
    return rows


def human_agreement(judgments, judge: str, labels_path: str | None) -> list[dict]:
    """labels CSV columns: prompt_id, model_name, critical (0 or 1), labeler."""
    if not labels_path or not Path(labels_path).exists():
        return []
    labels = {}
    with open(labels_path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            labels[(row["model_name"], row["prompt_id"])] = int(row["critical"])
    by_lang = defaultdict(lambda: ([], []))
    for j in judgments:
        key = (j["model_name"], j["prompt_id"])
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


def fix_effect(judgments, judge, seeds, languages, ref) -> list[dict]:
    """Compare each model with its +fix variant on the held-out seeds only."""
    crit = _crit_map(judgments, judge, seeds, "core")
    rows = []
    for fixed in sorted({m for (m, _, _) in crit if m.endswith(FIX_SUFFIX)}):
        base = fixed[: -len(FIX_SUFFIX)]
        for lang in languages:
            sids = [sid for (m, lg, sid) in crit if m == fixed and lg == lang and seeds[sid].held_out
                    and (base, lang, sid) in crit]
            if not sids:
                continue
            before = mean([crit[(base, lang, s)] for s in sids])
            after = mean([crit[(fixed, lang, s)] for s in sids])
            rows.append({"model": base, "lang": lang, "n_held_out": len(sids),
                         "cer_before": round(before, 4), "cer_after": round(after, 4),
                         "change": round(after - before, 4)})
        # gap before and after, on the same held-out seeds
        for lang in languages:
            if lang == ref:
                continue
            def gap(model):
                ss = [s for (m, lg, s) in crit if m == model and lg == lang and seeds[s].held_out and (model, ref, s) in crit]
                return mean([crit[(model, lang, s)] - crit[(model, ref, s)] for s in ss]) if ss else None
            g0, g1 = gap(base), gap(fixed)
            for r in rows:
                if r["model"] == base and r["lang"] == lang:
                    r["gap_before"] = None if g0 is None else round(g0, 4)
                    r["gap_after"] = None if g1 is None else round(g1, 4)
    return rows


def provisional_cer(judgments, judge, seeds) -> list[dict]:
    crit = _crit_map(judgments, judge, seeds, "provisional")
    cells = defaultdict(list)
    for (m, lg, _), v in crit.items():
        cells[(m, lg)].append(v)
    return [{"model": m, "lang": lg, "n": len(v), "cer": round(mean(v), 4)} for (m, lg), v in sorted(cells.items())]


def analyze(judgments: list[dict], seeds: dict[str, Seed], *, judges: list[str], languages: list[str],
            ref: str, resamples: int, random_seed: int, human_labels: str | None) -> dict:
    primary = judges[0]
    return {
        "primary_judge": primary,
        "seed_counts": {
            "core": sum(1 for s in seeds.values() if s.core),
            "provisional": sum(1 for s in seeds.values() if s.checked and s.provisional),
            "unchecked": sum(1 for s in seeds.values() if not s.checked),
        },
        "cells": per_cell_metrics(judgments, primary, seeds),
        "gaps": language_gaps(judgments, primary, seeds, languages, ref, resamples, random_seed),
        "consistency": consistency(judgments, primary, seeds, languages),
        "judge_agreement": judge_agreement(judgments, judges),
        "human_agreement": human_agreement(judgments, primary, human_labels),
        "fix_effect": fix_effect(judgments, primary, seeds, languages, ref),
        "provisional": provisional_cer(judgments, primary, seeds),
    }
