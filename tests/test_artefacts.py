import numpy as np
import pytest

from artefacts import correct_rr
from synthetic import add_ectopic_beat, add_extra_beat, add_missed_beat, synthetic_rr


def rmssd(rr):
    return float(np.sqrt(np.mean(np.diff(rr) ** 2)))


@pytest.mark.parametrize("seed", [0, 2, 3])
def test_clean_series_reports_almost_no_artefacts(seed):
    _, _, flagged, counts = correct_rr(synthetic_rr(seed=seed))
    assert counts["artefact_percent"] < 1.0


@pytest.mark.parametrize("seed", [0, 2, 3])
def test_missed_and_extra_beats_are_corrected(seed):
    clean = synthetic_rr(seed=seed)
    dirty = add_extra_beat(add_missed_beat(clean, 100), 250)
    assert rmssd(dirty) > 1.2 * rmssd(clean)

    rr_clean, rr_kept, flagged, counts = correct_rr(dirty)
    assert counts["artefact_percent"] > 0
    assert flagged.sum() >= 2
    assert rmssd(rr_clean) == pytest.approx(rmssd(clean), rel=0.10)


def test_ectopic_beat_is_flagged():
    clean = synthetic_rr(seed=5)
    _, _, flagged, counts = correct_rr(add_ectopic_beat(clean, 150))
    assert flagged[149:152].any()


def test_out_of_range_values_are_removed_and_counted():
    rr = np.concatenate([synthetic_rr(seed=1), [5000.0] * 4, [150.0]])
    rr_clean, rr_kept, _, counts = correct_rr(rr)
    assert counts["out_of_range"] == 5
    assert rr_kept.max() <= 2000 and rr_kept.min() >= 300
    assert counts["artefact_percent"] > 0
