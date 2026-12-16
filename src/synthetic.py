"""Synthetic RR series for tests, examples and documentation figures.

Not anyone's real data: a mean interval with a respiratory oscillation, a slower
(~0.08 Hz) oscillation and autocorrelated noise. Deterministic for a given seed.
"""
import numpy as np


def synthetic_rr(duration_s: float = 420, mean_rr: float = 1050, resp_amp: float = 35,
                 lf_amp: float = 20, noise: float = 12, resp_hz: float = 0.22, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    rr, t, e = [], 0.0, 0.0
    while t < duration_s:
        e = 0.6 * e + rng.normal(0, noise)
        x = mean_rr + resp_amp * np.sin(2 * np.pi * resp_hz * t) + lf_amp * np.sin(2 * np.pi * 0.08 * t + 1) + e
        rr.append(x)
        t += x / 1000.0
    return np.array(rr)


def add_missed_beat(rr, i: int) -> np.ndarray:
    """Merge beats i and i+1, as if the strap missed one R peak."""
    rr = list(rr)
    rr[i] = rr[i] + rr.pop(i + 1)
    return np.array(rr)


def add_extra_beat(rr, i: int, split: float = 0.4) -> np.ndarray:
    """Split beat i in two, as if noise was detected as an R peak."""
    rr = list(rr)
    x = rr[i]
    rr[i:i + 1] = [x * split, x * (1 - split)]
    return np.array(rr)


def add_ectopic_beat(rr, i: int, early: float = 0.25) -> np.ndarray:
    """A premature beat: a short interval followed by a compensatory long one."""
    rr = np.array(rr, dtype=float)
    shift = rr[i] * early
    rr[i] -= shift
    rr[i + 1] += shift
    return rr
