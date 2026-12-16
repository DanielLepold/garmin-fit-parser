"""Example figures for the README and the article. Synthetic data only.

Run from the repository root:  python docs/figures/make_figures.py
"""
import math
import os
import sys
from datetime import date, timedelta

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import hrv_history  # noqa: E402
from hrv_metrics import MorningHRV, analyse_with_series, compute_metrics  # noqa: E402
from poincare_plot import draw_sd_ellipse, plot_poincare, plot_trend  # noqa: E402
from synthetic import add_ectopic_beat, add_extra_beat, add_missed_beat, synthetic_rr  # noqa: E402

DAY = date(2026, 12, 17)


def poincare_example():
    rr = synthetic_rr(mean_rr=1080, resp_amp=40, lf_amp=45, seed=7)
    result, s = analyse_with_series(rr, DAY)
    plot_poincare(s["rr_kept"], s["flagged"], result, save_path=os.path.join(HERE, "poincare-example.png"), show=False)
    return result


def artefact_example():
    clean = synthetic_rr(mean_rr=1080, resp_amp=40, lf_amp=45, seed=7)
    dirty = add_extra_beat(add_missed_beat(add_ectopic_beat(clean, 150), 230), 330)
    result, s = analyse_with_series(dirty, DAY)
    plot_poincare(s["rr_kept"], s["flagged"], result, save_path=os.path.join(HERE, "poincare-artefacts.png"),
                  show=False)
    clean_result, _ = analyse_with_series(clean, DAY)
    dirty_window = analyse_with_series(dirty, DAY)[1]["rr_kept"]
    print(f"artefacts: clean RMSSD {clean_result.rmssd:.1f}, uncorrected {compute_metrics(dirty_window)['rmssd']:.1f}, "
          f"corrected {result.rmssd:.1f}, artefacts {result.artefact_percent:.1f}%")


def rested_vs_tired():
    """Two mornings on the same axes: a wide ellipse when rested, a narrow one when tired."""
    lo, hi = 700, 1300
    rested = synthetic_rr(mean_rr=1080, resp_amp=40, lf_amp=45, seed=11)
    # Tired: faster heart rate and almost no slow or respiratory oscillation left, only small
    # uncorrelated beat-to-beat noise, so SD1 and SD2 are both small and similar: a round "ball"
    # instead of a long ellipse (the narrow pattern described by Mourot et al., 2004).
    tired = 880 + np.random.default_rng(12).normal(0, 10, 480)
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4), sharex=True, sharey=True)
    for ax, rr, title in ((axes[0], rested, "Wide pattern\nRested morning"),
                          (axes[1], tired, "Narrow pattern\nTired morning")):
        r, s = analyse_with_series(rr, DAY)
        k = s["rr_kept"]
        ax.plot([lo, hi], [lo, hi], color="gray", linestyle=":", linewidth=1, zorder=1)
        ax.scatter(k[:-1], k[1:], s=10, color="dimgray", alpha=0.55, zorder=2)
        draw_sd_ellipse(ax, r.mean_rr, r.sd1, r.sd2)
        ax.text(0.04, 0.96, f"HR {r.mean_hr:.0f} bpm\nRMSSD {r.rmssd:.0f} ms\nSD1 {r.sd1:.0f} ms\nSD2 {r.sd2:.0f} ms",
                transform=ax.transAxes, fontsize=11, va="top", family="monospace")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_aspect("equal")
        ax.grid(True, alpha=0.3)
        ax.set_xlabel("RR(n)  [ms]")
        ax.set_title(title, fontsize=12)
    axes[0].set_ylabel("RR(n+1)  [ms]")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "poincare-rested-vs-tired.png"), dpi=130, bbox_inches="tight")
    plt.close(fig)


# Hand-written last 21 mornings: normal days, one bad morning, normal days,
# a five-day bad stretch, then recovery.
LAST_THREE_WEEKS = [4.24, 4.18,
                    4.00,
                    4.22, 4.26, 4.17, 4.25, 4.19, 4.15, 4.28,
                    3.88, 3.86, 3.90, 3.92, 3.95,
                    4.14, 4.22, 4.27, 4.18, 4.24, 4.20]


def trend_example(seed: int = 1, today: MorningHRV = None):
    """Eight weeks of mornings: normal variation, one bad morning, then a bad stretch.

    The values are shifted so that the last day is `today` (the Poincaré example), which then
    replaces it; that keeps the example output in the README and the article consistent.
    """
    offset = (today.ln_rmssd - LAST_THREE_WEEKS[-1]) if today is not None else 0.0
    rng = np.random.default_rng(seed)
    start = DAY - timedelta(days=55)
    history = []
    for i in range(56):
        d = start + timedelta(days=i)
        skip = rng.random() < 0.12
        ln = 4.20 + float(np.clip(rng.normal(0, 0.12), -0.25, 0.25))
        if i >= 56 - len(LAST_THREE_WEEKS):
            ln, skip = LAST_THREE_WEEKS[i - (56 - len(LAST_THREE_WEEKS))], False
        if skip:
            continue
        ln += offset
        rmssd = math.exp(ln)
        history.append(MorningHRV(date=d, n_beats=300, duration_s=300, artefact_percent=0.5, mean_rr=1050,
                                  mean_hr=57.1, rmssd=rmssd, ln_rmssd=ln, sdnn=60, sd1=rmssd / math.sqrt(2),
                                  sd2=75, sd1_sd2=rmssd / math.sqrt(2) / 75, accepted=True))
    if today is not None:
        history[-1] = today
    latest = hrv_history.trend(history, history[-1].date)
    plot_trend(history, latest, save_path=os.path.join(HERE, "trend-example.png"), show=False)
    for r in history[-22:]:
        t = hrv_history.trend(history, r.date)
        print(r.date, f"{r.ln_rmssd:.2f}", t["status_today"], t["status_7d"], "|", t["decision"][:40])
    return history, latest


if __name__ == "__main__":
    example = poincare_example()
    artefact_example()
    rested_vs_tired()
    history, latest = trend_example(today=example)
    print("\nExample output:\n")
    import main  # noqa: E402
    main.print_day(example, latest)
