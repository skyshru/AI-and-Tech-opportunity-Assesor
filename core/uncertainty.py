"""Uncertainty treatment: seeded Monte Carlo over assumption ranges, rank stability and break-even analysis.

The ranges are analyst-set bands around the current assumption values. The output shows how sensitive the result is
to assumption uncertainty. It is NOT a statistical confidence interval: it ignores correlation between assumptions
and says nothing about errors in the model structure.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .assumptions import COST_PER_HOUR_SPEC, GLOBAL_ASSUMPTIONS, HEADROOM_PRIORS, USE_CASE_ASSUMPTIONS
from .data import USE_CASES
from .model import (Config, _flex, headroom_prior, headroom_value, priority_ranks_fast, sensitivity, value_case)

SIM_GLOBALS = ["discount_rate", "build_exponent", "readiness_floor", "integration_pct", "run_floor_pct"]
DEFAULT_N, DEFAULT_SEED, DEFAULT_BAND = 1000, 7, 0.30


def _tri(rng: np.random.Generator, lo: float, mode: float, hi: float, n: int) -> np.ndarray:
    """Triangular draws with the current value as the most likely value. Degenerate ranges return a constant."""
    mode = min(max(mode, lo), hi)
    if hi <= lo:
        return np.full(n, mode)
    return rng.triangular(lo, mode, hi, n)


def simulate(cfg: Config, n: int = DEFAULT_N, seed: int = DEFAULT_SEED, band: float = DEFAULT_BAND) -> dict:
    """Draw every assumption from a triangular distribution and recompute NPV and ranking for each draw.

    - Use-case and global assumptions: current value +/- `band` (relative), limited to the allowed range.
    - Headroom: the evidence-based prior range for the use case's public-evidence status, centred on the value in use.
    - Reproducible: the same seed gives the same result.
    """
    rng = np.random.default_rng(seed)
    g = cfg.g()
    draws: dict[tuple, np.ndarray] = {}
    for uc, lst in USE_CASE_ASSUMPTIONS.items():
        for a in lst:
            cur = cfg.p(uc)[a.key]
            lo, hi = _flex(a.low, a.high, cur, band)
            draws[("p", uc, a.key)] = _tri(rng, lo, cur, hi, n)
        prior = headroom_prior(cfg.company, uc)
        draws[("h", uc, "headroom")] = _tri(rng, prior["low"], headroom_value(cfg, uc), prior["high"], n)
    for a in GLOBAL_ASSUMPTIONS:
        if a.key in SIM_GLOBALS:
            lo, hi = _flex(a.low, a.high, g[a.key], band)
            draws[("g", "-", a.key)] = _tri(rng, lo, g[a.key], hi, n)
    lo, hi = _flex(COST_PER_HOUR_SPEC.low, COST_PER_HOUR_SPEC.high, g["cost_per_hour"], band)
    draws[("g", "-", "cost_per_hour")] = _tri(rng, lo, g["cost_per_hour"], hi, n)

    ucs = list(USE_CASES)
    npv = np.zeros((n, len(ucs)))
    rank = np.zeros((n, len(ucs)), dtype=int)
    for i in range(n):
        gi = dict(cfg.globals_)
        pi = {uc: dict(cfg.params.get(uc, {})) for uc in ucs}
        hi_ = {}
        for (kind, uc, key), arr in draws.items():
            v = float(arr[i])
            if kind == "g":
                gi[key] = v
            elif kind == "h":
                hi_[uc] = v
            else:
                pi[uc][key] = v
        c = Config(company=cfg.company, employees=cfg.employees, scenario=cfg.scenario, globals_=gi, params=pi, headroom=hi_,
                   weights=cfg.weights, basis=cfg.basis, max_parallel=cfg.max_parallel)
        ranks, npv_m = priority_ranks_fast(c)
        npv[i] = [npv_m[u] for u in ucs]
        rank[i] = [ranks[u] for u in ucs]

    base_rank, base = priority_ranks_fast(cfg)
    rows = []
    for j, uc in enumerate(ucs):
        col = npv[:, j]
        rows.append({
            "uc": uc, "Use case": USE_CASES[uc]["name"], "Base-case NPV ($M)": base[uc], "NPV P10 ($M)": float(np.percentile(col, 10)),
            "NPV median ($M)": float(np.percentile(col, 50)), "NPV P90 ($M)": float(np.percentile(col, 90)),
            "Probability NPV > 0": float((col > 0).mean()), "Probability ranked #1": float((rank[:, j] == 1).mean()),
            "Probability in top 3": float((rank[:, j] <= 3).mean()), "Median rank": float(np.median(rank[:, j])),
            "Base-case rank": int(base_rank[uc]),
        })
    summary = pd.DataFrame(rows).sort_values("Base-case rank").reset_index(drop=True)
    return {"npv": pd.DataFrame(npv, columns=ucs), "rank": pd.DataFrame(rank, columns=ucs), "summary": summary,
            "n": n, "seed": seed, "band": band, "n_varied": len(draws)}


# ---------------------------------------------------------------- break-even
def _spec(cfg: Config, uc: str, key: str):
    """Return (name, low, high, current, make) for the assumption `key`."""
    if key == "headroom":
        return "Opportunity headroom", 0.0, 1.0, headroom_value(cfg, uc), lambda v: cfg.with_headroom(uc, v)
    for a in USE_CASE_ASSUMPTIONS[uc]:
        if a.key == key:
            return a.name, a.low, a.high, cfg.p(uc)[key], lambda v: cfg.with_param(uc, key, v)
    if key == "cost_per_hour":
        a = COST_PER_HOUR_SPEC
        return a.name, a.low, a.high, cfg.g()["cost_per_hour"], lambda v: cfg.with_global("cost_per_hour", v)
    for a in GLOBAL_ASSUMPTIONS:
        if a.key == key:
            return a.name, a.low, a.high, cfg.g()[key], lambda v: cfg.with_global(key, v)
    raise KeyError(key)


def break_even(cfg: Config, uc: str, key: str, tol: float = 1e-6) -> dict:
    """Value of one assumption at which the use case's NPV (selected basis) crosses zero, holding all else fixed.
    Returns value=None when NPV does not change sign within the assumption's allowed range."""
    name, lo, hi, cur, make = _spec(cfg, uc, key)
    f = lambda v: value_case(make(v), uc)["npv"]
    flo, fhi, fcur = f(lo), f(hi), f(cur)
    out = {"key": key, "Assumption": name, "Current": cur, "Allowed low": lo, "Allowed high": hi, "Current NPV ($M)": fcur / 1e6,
           "Break-even": None, "Margin": None, "Reading": ""}
    if flo == 0:
        be = lo
    elif fhi == 0:
        be = hi
    elif flo * fhi > 0:
        sign = "positive" if flo > 0 else "negative"
        out["Reading"] = f"NPV stays {sign} across the whole allowed range of {name.lower()}."
        return out
    else:
        a, b = lo, hi
        for _ in range(80):
            m = (a + b) / 2
            fm = f(m)
            if fm == 0 or (b - a) < tol * max(1.0, abs(b)):
                break
            if (flo < 0) == (fm < 0):
                a, flo = m, fm
            else:
                b = m
        be = (a + b) / 2
    out["Break-even"] = be
    out["Margin"] = None if cur == 0 else (be - cur) / abs(cur)
    verb = "turns positive" if fcur <= 0 else "falls to zero"
    side = "rises above" if be > cur else "falls below"
    out["Reading"] = f"NPV {verb} if {name.lower()} {side} {be:,.4g} (currently {cur:,.4g})."
    return out


def break_evens(cfg: Config, uc: str, top: int = 6) -> pd.DataFrame:
    """Break-even values for the assumptions with the largest NPV swing."""
    keys = list(sensitivity(cfg, uc)["key"].head(top))
    return pd.DataFrame([break_even(cfg, uc, k) for k in keys])
