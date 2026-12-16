import math
from datetime import date, timedelta

import numpy as np
import pytest

import hrv_history as H
from hrv_metrics import MorningHRV

TODAY = date(2026, 12, 17)


def day(d: date, ln: float, accepted: bool = True) -> MorningHRV:
    rmssd = math.exp(ln)
    return MorningHRV(date=d, n_beats=300, duration_s=300.0, artefact_percent=0.5, mean_rr=1000.0,
                      mean_hr=60.0, rmssd=rmssd, ln_rmssd=ln, sdnn=50.0, sd1=rmssd / math.sqrt(2),
                      sd2=60.0, sd1_sd2=0.5, accepted=accepted,
                      reason=None if accepted else "artefacts 9.0% > 5%")


def baseline_days(n=28, mean=4.2, spread=0.3, end=TODAY - timedelta(days=7)):
    """n alternating values mean +- spread on the days up to `end` (inside the 28-day window)."""
    return [day(end - timedelta(days=i), mean + (spread if i % 2 else -spread)) for i in range(n)]


def test_building_baseline_before_14_measurements():
    hist = baseline_days(n=13) + [day(TODAY, 4.2)]
    t = H.trend(hist, TODAY)
    assert t["baseline"] is None
    assert t["n_baseline"] == 13
    assert "Building baseline (13/14" in t["decision"]


def test_baseline_ready_at_14_and_excludes_today_and_old_days():
    old = [day(TODAY - timedelta(days=40 + i), 9.9) for i in range(5)]  # outside 28 days
    hist = old + baseline_days(n=14, end=TODAY - timedelta(days=1)) + [day(TODAY, 1.0)]
    t = H.trend(hist, TODAY)
    assert t["n_baseline"] == 14
    assert t["baseline"] == pytest.approx(4.2)


def test_band_is_mean_plus_minus_half_sd():
    hist = baseline_days(n=20, end=TODAY - timedelta(days=8))
    t = H.trend(hist, TODAY)
    values = [r.ln_rmssd for r in hist]
    sd = np.std(values, ddof=1)
    assert t["swc"] == pytest.approx(0.5 * sd / np.mean(values))
    assert t["band_low"] == pytest.approx(np.mean(values) - 0.5 * sd)
    assert t["band_high"] == pytest.approx(np.mean(values) + 0.5 * sd)


def test_rolling_needs_three_of_seven():
    base = baseline_days()
    two = base + [day(TODAY, 4.2), day(TODAY - timedelta(days=3), 4.2)]
    t = H.trend(two, TODAY)
    assert t["rolling7"] is None and t["n7"] == 2
    assert "not enough data" in t["decision"]
    three = two + [day(TODAY - timedelta(days=6), 4.2)]
    t = H.trend(three, TODAY)
    assert t["rolling7"] == pytest.approx(4.2) and t["n7"] == 3
    eight_days_ago = two + [day(TODAY - timedelta(days=7), 4.2)]  # outside the 7-day window
    assert H.trend(eight_days_ago, TODAY)["rolling7"] is None


def test_rejected_days_are_ignored():
    base = baseline_days()
    hist = base + [day(TODAY - timedelta(days=i), 1.0, accepted=False) for i in range(1, 4)] + [day(TODAY, 4.2)]
    t = H.trend(hist, TODAY)
    assert t["n7"] == 1


def week(today_ln, others_ln):
    return [day(TODAY - timedelta(days=i), others_ln) for i in range(1, 5)] + [day(TODAY, today_ln)]


@pytest.mark.parametrize("today_ln, others_ln, expected, warn", [
    (4.2, 4.2, H.DECISION_AS_PLANNED, False),           # both within
    (3.8, 4.2, H.DECISION_EASY_NO_INTERVALS, False),    # today below, 7-day within
    (4.2, 3.6, H.DECISION_EASY, False),                 # 7-day below, today within
    (3.5, 3.6, H.DECISION_REST, False),                 # both below
    (4.6, 4.6, H.DECISION_AS_PLANNED, True),            # 7-day above: warning, no upgrade
    (3.5, 4.8, H.DECISION_EASY_NO_INTERVALS, True),     # today below, 7-day above
])
def test_decisions(today_ln, others_ln, expected, warn):
    hist = baseline_days() + week(today_ln, others_ln)
    t = H.trend(hist, TODAY)
    assert t["decision"].startswith(expected)
    assert (H.WARNING_ABOVE in t["decision"]) == warn


def test_csv_round_trip_and_replace(tmp_path):
    path = str(tmp_path / "sub" / "hist.csv")
    H.append(day(TODAY, 4.0), path)
    H.append(day(TODAY - timedelta(days=1), 4.1, accepted=False), path)
    H.append(day(TODAY, 4.3), path)  # replaces
    all_rows = H.load_all(path)
    assert [r.date for r in all_rows] == [TODAY - timedelta(days=1), TODAY]
    assert all_rows[1].ln_rmssd == pytest.approx(4.3)
    assert all_rows[0].reason == "artefacts 9.0% > 5%"
    assert [r.date for r in H.load(path)] == [TODAY]
