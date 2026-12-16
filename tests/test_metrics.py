import math

import numpy as np
import pytest

from hrv_metrics import compute_metrics


def test_alternating_series():
    m = compute_metrics([800, 820] * 150)
    assert m["rmssd"] == pytest.approx(20.0)
    assert m["ln_rmssd"] == pytest.approx(math.log(20.0))
    assert m["sd1"] == pytest.approx(20.0 / math.sqrt(2))
    assert m["sdnn"] == pytest.approx(np.std([800, 820] * 150, ddof=1))
    assert m["sdnn"] == pytest.approx(10.02, abs=0.01)
    assert m["mean_hr"] == pytest.approx(74.07, abs=0.01)


def test_sd2_never_negative():
    # SD1 > SDNN*sqrt(2) cannot happen mathematically, but rounding must not produce a negative radicand.
    rng = np.random.default_rng(0)
    for _ in range(50):
        m = compute_metrics(rng.normal(900, 40, 200))
        assert m["sd2"] >= 0
    assert compute_metrics([800, 1000] * 100)["sd2"] >= 0


def test_constant_series():
    m = compute_metrics([1000.0] * 300)
    assert m["rmssd"] == 0
    assert math.isnan(m["ln_rmssd"])
    assert m["sd2"] == 0
    assert m["mean_hr"] == pytest.approx(60.0)
