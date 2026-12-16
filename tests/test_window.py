from datetime import date

import numpy as np

from hrv_metrics import analyse, select_window


def test_window_skips_settling_minute():
    rr = [1000.0] * 400  # 400 s
    w = select_window(rr, settle_s=60, window_s=300)
    assert len(w) == 300


def test_short_recording_rejected():
    rng = np.random.default_rng(3)
    rr = list(1000 + rng.normal(0, 20, 200))  # ~200 s
    r = analyse(rr, date(2026, 12, 17))
    assert not r.accepted
    assert "window shorter than 240 s" in r.reason


def test_signal_loss_counts_as_missing_time():
    # Garmin writes 5000 ms placeholders when the strap delivers no beats.
    rng = np.random.default_rng(4)
    rr = list(1000 + rng.normal(0, 20, 250)) + [5000.0] * 30  # signal lost after ~250 s
    r = analyse(rr, date(2026, 12, 17))
    assert not r.accepted
    assert "window shorter than 240 s" in r.reason
