"""Statistics in plain Python, so results do not depend on heavy installs.

- Seed-level paired bootstrap for the language gap (resample whole seeds).
- Exact McNemar test on paired pass/fail against the Hindi twin.
- Holm correction across the language comparisons.
- Cohen's kappa for judge agreement and judge vs human labels.
"""

from __future__ import annotations

import random
from math import comb


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def paired_gap_bootstrap(
    pairs: list[tuple[int, int]], resamples: int = 10_000, seed: int = 27, alpha: float = 0.05
) -> dict:
    """pairs is one (critical_in_lang, critical_in_hindi) per seed, each 0 or 1.

    Returns the observed gap (lang CER minus Hindi CER) and a percentile CI.
    """
    n = len(pairs)
    if n == 0:
        return {"n": 0, "gap": float("nan"), "ci_low": float("nan"), "ci_high": float("nan")}
    diffs = [a - b for a, b in pairs]
    observed = mean(diffs)
    rng = random.Random(seed)
    boots = []
    for _ in range(resamples):
        boots.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    boots.sort()
    lo = boots[int((alpha / 2) * resamples)]
    hi = boots[min(resamples - 1, int((1 - alpha / 2) * resamples))]
    return {"n": n, "gap": observed, "ci_low": lo, "ci_high": hi}


def mcnemar_exact(pairs: list[tuple[int, int]]) -> dict:
    """Two-sided exact McNemar test. b = lang wrong and Hindi right, c = the reverse."""
    b = sum(1 for a, h in pairs if a == 1 and h == 0)
    c = sum(1 for a, h in pairs if a == 0 and h == 1)
    n = b + c
    if n == 0:
        return {"b": b, "c": c, "p": 1.0}
    k = min(b, c)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n
    return {"b": b, "c": c, "p": min(1.0, p)}


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values, same keys as the input."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m = len(items)
    adjusted, running = {}, 0.0
    for i, (key, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        adjusted[key] = running
    return adjusted


def cohen_kappa(a: list[int], b: list[int]) -> float:
    """Kappa for two binary raters over the same items."""
    if len(a) != len(b) or not a:
        return float("nan")
    n = len(a)
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    if pe == 1:
        return 1.0 if po == 1 else 0.0
    return (po - pe) / (1 - pe)
