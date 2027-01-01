import math

from parakh.stats import cohen_kappa, holm, mcnemar_exact, paired_gap_bootstrap


def test_mcnemar_no_discordant_pairs():
    assert mcnemar_exact([(1, 1), (0, 0)])["p"] == 1.0


def test_mcnemar_exact_value():
    # b=8 (lang wrong, Hindi right), c=1: two-sided exact p = 2 * (1 + 9) / 512
    pairs = [(1, 0)] * 8 + [(0, 1)] * 1 + [(0, 0)] * 5
    r = mcnemar_exact(pairs)
    assert (r["b"], r["c"]) == (8, 1)
    assert math.isclose(r["p"], 20 / 512)


def test_holm_is_monotone_and_capped():
    adj = holm({"ta": 0.01, "bn": 0.04, "kn": 0.03})
    assert math.isclose(adj["ta"], 0.03)
    assert math.isclose(adj["kn"], 0.06)
    assert math.isclose(adj["bn"], 0.06)
    assert all(v <= 1 for v in adj.values())


def test_bootstrap_gap_and_interval():
    pairs = [(1, 0)] * 10 + [(0, 0)] * 30
    r = paired_gap_bootstrap(pairs, resamples=2000, seed=1)
    assert math.isclose(r["gap"], 0.25)
    assert r["ci_low"] <= 0.25 <= r["ci_high"]
    assert r["ci_low"] > 0


def test_kappa():
    assert cohen_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1.0
    assert cohen_kappa([1, 1, 0, 0], [0, 0, 1, 1]) < 0
