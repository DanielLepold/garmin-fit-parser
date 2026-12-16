"""RR artefact handling: physiological pre-filter, then Lipponen & Tarvainen (2019)
beat classification and correction as implemented in NeuroKit2 (method="Kubios").

Written against neurokit2 0.3.0, where
`signal_fixpeaks(peaks, sampling_rate, iterative, method="Kubios")` returns
`(artifacts, peaks_clean)`. `artifacts` holds index lists under "ectopic",
"missed", "extra" and "longshort". Index i refers to the interval that ends at
peaks[i], i.e. rr[i - 1] when peaks[0] is the synthetic start at 0.

With iterative=True the returned artifacts are those of the last pass only, so
the beats are counted with a single classification pass on the original series
and the correction itself uses the iterative mode.
"""
import warnings

import numpy as np

RR_MIN_MS = 300.0
RR_MAX_MS = 2000.0
ARTEFACT_TYPES = ("ectopic", "missed", "extra", "longshort")


def _fixpeaks(peaks: np.ndarray, iterative: bool):
    import neurokit2 as nk  # slow import; keep it out of module import time

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        artifacts, peaks_clean = nk.signal_fixpeaks(
            peaks, sampling_rate=1000, iterative=iterative, method="Kubios"
        )
    return artifacts, np.asarray(peaks_clean)


def correct_rr(rr_ms) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """Clean an RR series.

    Returns:
        rr_clean: corrected RR series (ms), used for the metrics.
        rr_kept: the series after the 300-2000 ms pre-filter, before correction.
        flagged: boolean mask over rr_kept, True where the beat was classified as an artefact.
        counts: original beat count, pre-filter removals, each artefact type, and artefact_percent.
    """
    rr = np.asarray(rr_ms, dtype=float)
    n_original = len(rr)
    in_range = (rr >= RR_MIN_MS) & (rr <= RR_MAX_MS)
    rr_kept = rr[in_range]
    counts = {"n_original": n_original, "out_of_range": int(n_original - in_range.sum())}
    flagged = np.zeros(len(rr_kept), dtype=bool)

    if len(rr_kept) < 10:
        counts.update({t: 0 for t in ARTEFACT_TYPES})
        counts["artefact_percent"] = 100.0 * counts["out_of_range"] / max(n_original, 1)
        return rr_kept.copy(), rr_kept, flagged, counts

    peaks = np.concatenate([[0.0], np.cumsum(rr_kept)]).round().astype(int)

    artifacts, _ = _fixpeaks(peaks, iterative=False)
    for kind in ARTEFACT_TYPES:
        idx = [i - 1 for i in artifacts.get(kind, []) if 1 <= i <= len(rr_kept)]
        counts[kind] = len(idx)
        flagged[idx] = True

    _, peaks_clean = _fixpeaks(peaks, iterative=True)
    rr_clean = np.diff(peaks_clean).astype(float)

    n_artefacts = counts["out_of_range"] + int(flagged.sum())
    counts["artefact_percent"] = 100.0 * n_artefacts / max(n_original, 1)
    return rr_clean, rr_kept, flagged, counts
