"""Day-by-day history of morning recordings and the trend decision.

Rules (see README / article for the studies):
- Track lnRMSSD (Plews et al. 2012, 2013).
- 7-day rolling mean over today and the previous 6 days; at least 3 valid
  measurements in that window (Plews et al. 2014), else "not enough data".
- Normal range ("band"): mean +- 0.5 SD of lnRMSSD over the previous 28 days,
  today excluded, with at least 14 measurements (Nuuttila et al. 2022).
  Written as in the smallest-worthwhile-change form: SWC = 0.5 * CV and
  band = baseline * (1 +- SWC), which is the same interval.
- Decision (Kiviniemi et al. 2007; Plews et al. 2012, 2013):
    today and 7-day mean below the band -> rest or very easy
    7-day mean below                    -> easy only
    today below, 7-day mean not below   -> easy only, no intervals
    otherwise                           -> train as planned
  A 7-day mean above the band never upgrades the day; it adds a warning
  (Le Meur et al. 2013).
"""
import csv
import math
import os
from datetime import date as date_type, timedelta
from typing import Optional

import numpy as np

from hrv_metrics import MorningHRV

DEFAULT_HISTORY_PATH = os.path.expanduser("~/.garmin-fit-parser/morning_hrv.csv")

ROLLING_DAYS = 7
MIN_ROLLING = 3
BASELINE_DAYS = 28
MIN_BASELINE = 14
SWC_FACTOR = 0.5

DECISION_REST = "Rest, mobility or very easy (Z1) for under 45 minutes."
DECISION_EASY = "Easy only: Z1 to Z2, technique, light strength."
DECISION_EASY_NO_INTERVALS = "Easy only, no intervals."
DECISION_AS_PLANNED = "Train as planned."
WARNING_ABOVE = ("7-day mean is above your usual range: during heavy training this can be a sign "
                 "of overreaching, so look closer before training harder.")

_INT_FIELDS = {"n_beats"}
_BOOL_FIELDS = {"accepted"}


def _to_row(result: MorningHRV) -> dict:
    row = result.as_dict()
    row["date"] = result.date.isoformat()
    row["reason"] = result.reason or ""
    return row


def _from_row(row: dict) -> MorningHRV:
    kwargs = {}
    for name in MorningHRV.field_names():
        value = row.get(name, "")
        if name == "date":
            kwargs[name] = date_type.fromisoformat(value)
        elif name == "reason":
            kwargs[name] = value or None
        elif name in _BOOL_FIELDS:
            kwargs[name] = value.strip().lower() == "true"
        elif name in _INT_FIELDS:
            kwargs[name] = int(float(value))
        else:
            kwargs[name] = float(value) if value not in ("", None) else float("nan")
    return MorningHRV(**kwargs)


def load_all(path: str = DEFAULT_HISTORY_PATH) -> list[MorningHRV]:
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return sorted((_from_row(r) for r in csv.DictReader(f)), key=lambda r: r.date)


def load(path: str = DEFAULT_HISTORY_PATH) -> list[MorningHRV]:
    """Accepted measurements only, sorted by date."""
    return [r for r in load_all(path) if r.accepted]


def append(result: MorningHRV, path: str = DEFAULT_HISTORY_PATH) -> None:
    """Add a day to the history; a day that is already there is replaced."""
    rows = {r.date: r for r in load_all(path)}
    rows[result.date] = result
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MorningHRV.field_names())
        writer.writeheader()
        for d in sorted(rows):
            writer.writerow(_to_row(rows[d]))
    os.replace(tmp, path)


def _status(value: Optional[float], low: Optional[float], high: Optional[float]) -> Optional[str]:
    if value is None or low is None or high is None:
        return None
    if value < low:
        return "below"
    if value > high:
        return "above"
    return "within"


def decide(status_today: Optional[str], status_7d: Optional[str]) -> str:
    if status_today == "below" and status_7d == "below":
        text = DECISION_REST
    elif status_7d == "below":
        text = DECISION_EASY
    elif status_today == "below":
        text = DECISION_EASY_NO_INTERVALS
    else:
        text = DECISION_AS_PLANNED
    if status_7d == "above":
        text += " " + WARNING_ABOVE
    return text


def trend(history: list[MorningHRV], today: date_type) -> dict:
    """Rolling mean, baseline band and decision for `today` from accepted measurements."""
    by_date = {r.date: r.ln_rmssd for r in history
               if r.accepted and r.ln_rmssd is not None and not math.isnan(r.ln_rmssd)}

    week = [v for d, v in by_date.items() if today - timedelta(days=ROLLING_DAYS - 1) <= d <= today]
    base = [v for d, v in by_date.items() if today - timedelta(days=BASELINE_DAYS) <= d < today]
    today_value = by_date.get(today)

    out = {
        "today": today_value,
        "rolling7": float(np.mean(week)) if len(week) >= MIN_ROLLING else None,
        "n7": len(week),
        "baseline": None, "n_baseline": len(base), "sd": None, "cv": None, "swc": None,
        "band_low": None, "band_high": None,
        "status_today": None, "status_7d": None,
    }

    if len(base) < MIN_BASELINE:
        out["decision"] = (f"Building baseline ({len(base)}/{MIN_BASELINE} measurements in the last "
                           f"{BASELINE_DAYS} days). Train by feel.")
        return out

    baseline = float(np.mean(base))
    sd = float(np.std(base, ddof=1))
    cv = sd / baseline
    swc = SWC_FACTOR * cv
    out.update(baseline=baseline, sd=sd, cv=cv, swc=swc,
               band_low=baseline * (1 - swc), band_high=baseline * (1 + swc))
    out["status_today"] = _status(today_value, out["band_low"], out["band_high"])
    out["status_7d"] = _status(out["rolling7"], out["band_low"], out["band_high"])

    if out["status_today"] is None and out["status_7d"] is None:
        out["decision"] = "No valid measurement today and not enough data for the 7-day mean. Train by feel."
        return out

    text = decide(out["status_today"], out["status_7d"])
    if out["rolling7"] is None:
        text += f" (7-day mean: not enough data, {len(week)}/{MIN_ROLLING} measurements)"
    elif today_value is None:
        text += " (No valid measurement today; based on the 7-day mean.)"
    out["decision"] = text
    return out
