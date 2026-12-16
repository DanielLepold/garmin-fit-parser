"""Time-domain and Poincaré metrics for one short morning recording.

Formulas:
    mean HR  = 60000 / mean(RR)
    RMSSD    = sqrt(mean(diff(RR)^2)),  lnRMSSD = ln(RMSSD)
    SDNN     = sample standard deviation of RR (ddof=1)
    SD1      = RMSSD / sqrt(2)
    SD2      = sqrt(2 * SDNN^2 - SD1^2)   (radicand clamped at 0)
The SD1/SD2 identities are from Brennan et al. (2001).
"""
import math
from dataclasses import asdict, dataclass, fields
from datetime import date as date_type
from typing import Optional

import numpy as np

import artefacts

MIN_WINDOW_S = 240.0


@dataclass
class MorningHRV:
    date: date_type
    n_beats: int
    duration_s: float
    artefact_percent: float
    mean_rr: float
    mean_hr: float
    rmssd: float
    ln_rmssd: float
    sdnn: float
    sd1: float
    sd2: float
    sd1_sd2: float
    accepted: bool
    reason: Optional[str] = None

    def as_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def field_names(cls) -> list[str]:
        return [f.name for f in fields(cls)]


def select_window(rr_ms, settle_s: float = 60.0, window_s: float = 300.0) -> np.ndarray:
    """Beats whose end time (from the start of the recording) is in (settle_s, settle_s + window_s].

    Uses the raw series, so gaps and implausible values still count as elapsed time.
    """
    rr = np.asarray(rr_ms, dtype=float)
    end_s = np.cumsum(rr) / 1000.0
    return rr[(end_s > settle_s) & (end_s <= settle_s + window_s)]


def compute_metrics(rr_ms) -> dict:
    rr = np.asarray(rr_ms, dtype=float)
    nan = float("nan")
    if len(rr) < 3:
        return dict(mean_rr=nan, mean_hr=nan, rmssd=nan, ln_rmssd=nan,
                    sdnn=nan, sd1=nan, sd2=nan, sd1_sd2=nan)
    mean_rr = float(rr.mean())
    rmssd = float(math.sqrt(np.mean(np.diff(rr) ** 2)))
    sdnn = float(np.std(rr, ddof=1))
    sd1 = rmssd / math.sqrt(2)
    sd2 = math.sqrt(max(2 * sdnn ** 2 - sd1 ** 2, 0.0))
    return dict(
        mean_rr=mean_rr,
        mean_hr=60000.0 / mean_rr,
        rmssd=rmssd,
        ln_rmssd=math.log(rmssd) if rmssd > 0 else nan,
        sdnn=sdnn,
        sd1=sd1,
        sd2=sd2,
        sd1_sd2=sd1 / sd2 if sd2 > 0 else nan,
    )


def analyse_with_series(rr_raw_ms, date: date_type, settle_s: float = 60.0, window_s: float = 300.0,
                        max_artefacts: float = 5.0) -> tuple[MorningHRV, dict]:
    """Window -> artefact correction -> metrics -> accept/reject.

    Returns the result and the series needed for the Poincaré plot:
    rr_kept (pre-filtered, uncorrected), flagged (mask over rr_kept), rr_clean (corrected).
    """
    window = select_window(rr_raw_ms, settle_s, window_s)
    rr_clean, rr_kept, flagged, counts = artefacts.correct_rr(window)
    duration_s = float(rr_kept.sum() / 1000.0)
    metrics = compute_metrics(rr_clean)

    reason = None
    min_window = min(MIN_WINDOW_S, window_s)
    if duration_s < min_window:
        reason = (f"window shorter than {min_window:.0f} s "
                  f"({duration_s:.0f} s of usable data after the first {settle_s:.0f} s)")
    elif counts["artefact_percent"] > max_artefacts:
        reason = f"artefacts {counts['artefact_percent']:.1f}% > {max_artefacts:g}%"
    elif math.isnan(metrics["ln_rmssd"]):
        reason = "RMSSD is zero or could not be computed"

    result = MorningHRV(
        date=date,
        n_beats=int(len(rr_clean)),
        duration_s=duration_s,
        artefact_percent=float(counts["artefact_percent"]),
        accepted=reason is None,
        reason=reason,
        **metrics,
    )
    series = {"rr_kept": rr_kept, "flagged": flagged, "rr_clean": rr_clean, "counts": counts}
    return result, series


def analyse(rr_raw_ms, date: date_type, settle_s: float = 60.0, window_s: float = 300.0,
            max_artefacts: float = 5.0) -> MorningHRV:
    return analyse_with_series(rr_raw_ms, date, settle_s, window_s, max_artefacts)[0]
