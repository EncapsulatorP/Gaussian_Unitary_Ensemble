'''
Zero finding utilities for real-valued signals.
'''
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, List, Tuple, Optional

import mpmath as mp


@dataclass
class ZeroScanConfig:
    t_min: float = 10.0
    t_max: float = 200.0
    dt: float = 0.02
    refine_max_iter: int = 80
    refine_tol: float = 1e-10
    max_zeros: Optional[int] = 200


def bracket_zeros(f: Callable[[float], float], cfg: ZeroScanConfig) -> List[Tuple[float, float]]:
    if not math.isfinite(cfg.dt) or cfg.dt <= 0:
        raise ValueError("dt must be finite and positive")
    if not (math.isfinite(cfg.t_min) and math.isfinite(cfg.t_max) and cfg.t_min <= cfg.t_max):
        raise ValueError("scan endpoints must be finite and ordered")
    if cfg.max_zeros is not None and cfg.max_zeros < 0:
        raise ValueError("max_zeros must be nonnegative")
    if cfg.max_zeros == 0:
        return []

    t = cfg.t_min
    fa = mp.mpf(f(t))
    brackets = [(t, t)] if fa == 0 else []
    while t < cfg.t_max and (cfg.max_zeros is None or len(brackets) < cfg.max_zeros):
        t2 = min(cfg.t_max, t + cfg.dt)
        if t2 <= t:
            raise ValueError("dt is too small to advance the grid at this height")
        fb = mp.mpf(f(t2))
        if fb == 0:
            brackets.append((t2, t2))
        elif fa * fb < 0:
            brackets.append((t, t2))
        t, fa = t2, fb
    return brackets


def refine_root_bisect(f: Callable[[float], float], a: float, b: float, cfg: ZeroScanConfig) -> float:
    if a == b:
        return a
    fa = mp.mpf(f(a))
    fb = mp.mpf(f(b))
    if fa == 0:
        return a
    if fb == 0:
        return b
    if fa * fb > 0:
        raise ValueError("Interval does not bracket a root.")

    lo, hi = mp.mpf(a), mp.mpf(b)
    for _ in range(cfg.refine_max_iter):
        mid = (lo + hi) / 2
        fm = mp.mpf(f(mid))
        if abs(fm) < cfg.refine_tol or abs(hi - lo) < cfg.refine_tol:
            return float(mid)
        if fa * fm < 0:
            hi, fb = mid, fm
        else:
            lo, fa = mid, fm
    return float((lo + hi) / 2)


def find_zeros(f: Callable[[float], float], cfg: ZeroScanConfig) -> List[float]:
    # Endpoints are emitted once, and sign-change brackets have disjoint
    # interiors. Neighbouring brackets may contain roots much closer than dt.
    return [refine_root_bisect(f, a, b, cfg) for a, b in bracket_zeros(f, cfg)]
