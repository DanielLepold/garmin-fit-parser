import math
from datetime import date, timedelta

from hrv_metrics import MorningHRV, analyse_with_series
from poincare_plot import plot_poincare, plot_trend
from synthetic import add_extra_beat, add_missed_beat, synthetic_rr


def test_poincare_png(tmp_path):
    rr = add_extra_beat(add_missed_beat(synthetic_rr(seed=1), 120), 260)
    result, s = analyse_with_series(rr, date(2026, 12, 17))
    out = tmp_path / "poincare.png"
    plot_poincare(s["rr_kept"], s["flagged"], result, save_path=str(out), show=False)
    assert out.exists() and out.stat().st_size > 10_000


def test_poincare_rejected_png(tmp_path):
    result, s = analyse_with_series(synthetic_rr(duration_s=200, seed=1), date(2026, 12, 17))
    assert not result.accepted
    out = tmp_path / "rejected.png"
    plot_poincare(s["rr_kept"], s["flagged"], result, save_path=str(out), show=False)
    assert out.exists() and out.stat().st_size > 10_000


def test_trend_png(tmp_path):
    start = date(2026, 10, 1)
    hist = []
    for i in range(45):
        ln = 4.2 + 0.15 * math.sin(i / 3) - (0.4 if 38 <= i <= 41 else 0)
        hist.append(MorningHRV(date=start + timedelta(days=i), n_beats=300, duration_s=300, artefact_percent=0.3,
                               mean_rr=1000, mean_hr=60, rmssd=math.exp(ln), ln_rmssd=ln, sdnn=50,
                               sd1=math.exp(ln) / math.sqrt(2), sd2=60, sd1_sd2=0.5, accepted=True))
    out = tmp_path / "trend.png"
    plot_trend(hist, save_path=str(out), show=False)
    assert out.exists() and out.stat().st_size > 10_000


def test_trend_empty(tmp_path):
    out = tmp_path / "empty.png"
    plot_trend([], save_path=str(out), show=False)
    assert out.exists()
