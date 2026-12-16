import pytest

from rr_extract import NoRRDataError, extract_rr_ms, rr_from_hrv_messages


def test_invalid_markers_are_skipped():
    messages = [
        {"time": [0.8, 0.82, 65.535, 65.535, 65.535]},
        {"time": [0.81, None, None, None, None]},
        {"time": None},
        {},
        {"time": [1.0]},
    ]
    assert rr_from_hrv_messages(messages) == pytest.approx([800.0, 820.0, 810.0, 1000.0])


def test_order_is_preserved():
    messages = [{"time": [0.9, 0.95]}, {"time": [1.1]}]
    assert rr_from_hrv_messages(messages) == pytest.approx([900.0, 950.0, 1100.0])


def test_not_fit_data():
    with pytest.raises((ValueError, NoRRDataError)):
        extract_rr_ms(b"this is not a fit file")


def test_error_message_is_helpful():
    assert "Log HRV" in str(NoRRDataError())
