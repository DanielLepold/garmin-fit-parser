"""Poincaré plot of one morning recording, and the lnRMSSD trend against the personal band."""
from datetime import datetime, time, timedelta
from typing import Optional

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse

import hrv_history
from hrv_metrics import MorningHRV

CLEAN_COLOR = "royalblue"
ARTEFACT_COLOR = "darkorange"
ELLIPSE_COLOR = "crimson"
BAND_COLOR = "forestgreen"


SD1_COLOR = "#c2185b"
SD2_COLOR = "#7cb342"


def draw_sd_ellipse(ax, mean_rr: float, sd1: float, sd2: float, scale: float = 2.0, color: str = "black",
                    label: Optional[str] = None):
    """Ellipse at scale x SD1 by scale x SD2 around the mean, with its two axes drawn as arrows.

    SD2 runs along the identity line (slower variability), SD1 across it (beat-to-beat variability).
    The coloured segments run from the centre to the ellipse edge.
    """
    m, u = mean_rr, 1 / np.sqrt(2)
    a2, a1 = scale * sd2, scale * sd1            # half-axes of the drawn ellipse
    ax.add_patch(Ellipse((m, m), width=2 * a2, height=2 * a1, angle=45, fill=False, color=color,
                         linewidth=1.8, zorder=5, label=label))
    reach = 1.6
    for length, direction in ((a2, (1, 1)), (a1, (-1, 1))):
        dx, dy = direction[0] * u, direction[1] * u
        ax.plot([m - dx * length * reach, m], [m - dy * length * reach, m], color="black", lw=1, zorder=4)
        ax.annotate("", xy=(m + dx * length * reach, m + dy * length * reach), xytext=(m, m), zorder=4,
                    arrowprops=dict(arrowstyle="-|>", color="black", lw=1, mutation_scale=12))
    ax.plot([m, m + a2 * u], [m, m + a2 * u], color=SD2_COLOR, lw=4.5, solid_capstyle="butt", zorder=6)
    ax.plot([m, m - a1 * u], [m, m + a1 * u], color=SD1_COLOR, lw=4.5, solid_capstyle="butt", zorder=6)
    tip2, tip1 = a2 * reach * u, a1 * reach * u
    ax.text(m + tip2 + 4, m + tip2 + 4, "SD2", color=SD2_COLOR, fontsize=11, fontweight="bold",
            ha="left", va="bottom", zorder=7)
    ax.text(m - tip1 - 4, m + tip1 + 4, "SD1", color=SD1_COLOR, fontsize=11, fontweight="bold",
            ha="right", va="bottom", zorder=7)


def _finish(fig, save_path: Optional[str], show: bool, close: Optional[bool]):
    """Save if asked; show (blocking) if asked; close unless shown or the caller keeps it open."""
    if save_path:
        fig.savefig(save_path, dpi=130, bbox_inches="tight")
    if show:
        plt.show()
    elif close if close is not None else True:
        plt.close(fig)
    return fig


def plot_poincare(rr_ms, artefact_mask, result: MorningHRV, axis=(500, 1500),
                  save_path: Optional[str] = None, show: bool = True, close: Optional[bool] = None):
    """Scatter RR(n) against RR(n+1).

    rr_ms is the uncorrected series (after the 300-2000 ms pre-filter) and artefact_mask marks the
    beats the correction changed, so you can see what was fixed. The ellipse and the numbers come
    from the corrected series (result).
    """
    rr = np.asarray(rr_ms, dtype=float)
    mask = np.asarray(artefact_mask, dtype=bool) if artefact_mask is not None else np.zeros(len(rr), bool)
    x, y = rr[:-1], rr[1:]
    pair_flagged = mask[:-1] | mask[1:] if len(rr) > 1 else np.zeros(0, bool)

    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    lo, hi = axis
    ax.plot([lo, hi], [lo, hi], color="gray", linestyle="--", linewidth=1, zorder=1, label="identity line")
    ax.scatter(x[~pair_flagged], y[~pair_flagged], s=16, color=CLEAN_COLOR, alpha=0.75, zorder=3,
               label=f"beats ({int((~pair_flagged).sum())} pairs)")
    if pair_flagged.any():
        ax.scatter(x[pair_flagged], y[pair_flagged], s=30, color=ARTEFACT_COLOR, edgecolor="black",
                   linewidth=0.5, zorder=4, label=f"artefacts, corrected ({int(pair_flagged.sum())} pairs)")

    if np.isfinite(result.sd1) and np.isfinite(result.sd2) and np.isfinite(result.mean_rr):
        draw_sd_ellipse(ax, result.mean_rr, result.sd1, result.sd2, color=ELLIPSE_COLOR,
                        label="ellipse, 2 x SD1 by 2 x SD2")

    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal")
    ax.set_xlabel("RR(n)  [ms]")
    ax.set_ylabel("RR(n+1)  [ms]")
    ax.grid(True, alpha=0.3)

    outside = int(((x < lo) | (x > hi) | (y < lo) | (y > hi)).sum())
    lines = [
        f"{result.date.isoformat()}",
        f"mean HR   {result.mean_hr:6.1f} bpm",
        f"RMSSD     {result.rmssd:6.1f} ms",
        f"lnRMSSD   {result.ln_rmssd:6.2f}",
        f"SD1       {result.sd1:6.1f} ms",
        f"SD2       {result.sd2:6.1f} ms",
        f"SD1/SD2   {result.sd1_sd2:6.2f}",
        f"beats     {result.n_beats:6d}",
        f"artefacts {result.artefact_percent:6.1f} %",
    ]
    if outside:
        lines.append(f"{outside} pairs outside the axes")
    ax.text(0.03, 0.97, "\n".join(lines), transform=ax.transAxes, va="top", ha="left", fontsize=9,
            family="monospace", bbox=dict(boxstyle="round", facecolor="white", edgecolor="#cccccc"))
    ax.legend(loc="lower right", fontsize=8)

    ax.set_title(f"Morning Poincaré plot  -  {result.date.isoformat()}", fontsize=13, fontweight="bold")
    if not result.accepted:
        fig.text(0.5, 0.005, f"Rejected: {result.reason}", ha="center", va="bottom", color="red", fontsize=10)
    return _finish(fig, save_path, show, close)


def daily_trend(history: list[MorningHRV]) -> list[tuple]:
    """(date, lnRMSSD, trend dict) for each accepted day, using only the data up to that day."""
    accepted = [r for r in history if r.accepted]
    return [(r.date, r.ln_rmssd, hrv_history.trend(accepted, r.date)) for r in accepted]


def plot_trend(history: list[MorningHRV], trend: Optional[dict] = None,
               save_path: Optional[str] = None, show: bool = True, close: Optional[bool] = None):
    """lnRMSSD per day, the 7-day rolling mean, and the personal band (mean +- 0.5 SD, previous 28 days).

    `trend` is the latest day's trend dict (for the subtitle); it is recomputed if not given.
    """
    days = daily_trend(history)
    fig, ax = plt.subplots(figsize=(12, 5.5))
    if not days:
        ax.text(0.5, 0.5, "No accepted measurements yet", ha="center", va="center", transform=ax.transAxes)
        return _finish(fig, save_path, show, close)

    dates = [d for d, _, _ in days]
    x = [datetime.combine(d, time(12)) for d in dates]
    values = np.array([v for _, v, _ in days])
    rolling = np.array([t["rolling7"] if t["rolling7"] is not None else np.nan for _, _, t in days])
    low = np.array([t["band_low"] if t["band_low"] is not None else np.nan for _, _, t in days])
    high = np.array([t["band_high"] if t["band_high"] is not None else np.nan for _, _, t in days])

    # The band is drawn per day, centred on the day, so gaps in the data stay visible.
    for d, lo_, hi_ in zip(dates, low, high):
        if np.isfinite(lo_):
            noon = datetime.combine(d, time(12))
            ax.fill_between([noon - timedelta(hours=12), noon + timedelta(hours=12)], lo_, hi_,
                            color=BAND_COLOR, alpha=0.22, linewidth=0)
    ax.plot([], [], color=BAND_COLOR, alpha=0.4, linewidth=8, label="normal range (28 days, mean +- 0.5 SD)")

    below = np.isfinite(low) & (values < low)
    ax.scatter(np.array(x)[~below], values[~below], color=CLEAN_COLOR, s=28, zorder=3, label="lnRMSSD")
    if below.any():
        ax.scatter(np.array(x)[below], values[below], color=ELLIPSE_COLOR, s=34, zorder=4,
                   label="lnRMSSD below range")
    ax.plot(x, rolling, color="black", linewidth=2, zorder=2, label="7-day mean")

    ax.set_ylabel("lnRMSSD")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=8)

    latest = trend if trend is not None else days[-1][2]
    ax.set_title("Morning HRV trend", fontsize=13, fontweight="bold")
    fig.text(0.5, -0.02, f"{dates[-1].isoformat()}: {latest['decision']}", ha="center", va="top",
             fontsize=9, color="dimgray", wrap=True)
    fig.tight_layout()
    return _finish(fig, save_path, show, close)
