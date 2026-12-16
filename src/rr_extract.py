"""Read beat-to-beat (RR) intervals from a Garmin FIT file.

With "Log HRV" enabled and a chest strap paired, Garmin writes `hrv` messages
(global message number 78). Each holds a `time` array of up to five RR
intervals in seconds; unused slots are invalid (0xFFFF -> 65.535 s, or None).
The optical wrist sensor does not produce these messages.
"""
from datetime import datetime
from typing import Iterable, Optional

from garmin_fit_sdk import Decoder, Stream

import utils

INVALID_RR_S = 65.0  # anything at or above this is the "invalid" marker (65.535 s)


class NoRRDataError(Exception):
    """The FIT file has no RR intervals (no chest strap or Log HRV off)."""

    def __init__(self, message: Optional[str] = None):
        super().__init__(message or (
            "No RR intervals found. Record with a chest strap, enable "
            "Settings > System > Advanced > Data Recording > Log HRV, "
            "and don't use Health Snapshot."
        ))


def rr_from_hrv_messages(hrv_messages: Iterable[dict]) -> list[float]:
    """Concatenate the valid RR values of `hrv` messages, in file order, in milliseconds."""
    rr_ms: list[float] = []
    for message in hrv_messages:
        for value in message.get("time") or []:
            if value is None or value >= INVALID_RR_S:
                continue
            rr_ms.append(float(value) * 1000.0)
    return rr_ms


def _decode(fit_bytes: bytes) -> dict:
    stream = utils.extract_fit_stream(fit_bytes)
    if stream is None:
        raise ValueError("Could not find a .fit file in the given data.")
    decoder = Decoder(Stream.from_byte_array(bytearray(stream.getvalue())))
    messages, errors = decoder.read()
    if errors and not messages:
        raise ValueError(f"Could not decode FIT data: {errors[0]}")
    return messages


def _rr_from_messages(messages: dict) -> list[float]:
    # garmin_fit_sdk 21.158 names message 78 "hrv", so the list is "hrv_mesgs".
    rr_ms = rr_from_hrv_messages(messages.get("hrv_mesgs", []))
    if not rr_ms:
        raise NoRRDataError()
    return rr_ms


def extract_rr_ms(fit_bytes: bytes) -> list[float]:
    """Return the recording's RR intervals in milliseconds.

    Raises NoRRDataError if the file has no `hrv` messages with valid values.
    """
    return _rr_from_messages(_decode(fit_bytes))


def read_recording(fit_bytes: bytes) -> tuple[list[float], Optional[datetime]]:
    """RR intervals (ms) and start time, decoding the file once."""
    messages = _decode(fit_bytes)
    return _rr_from_messages(messages), _start_time(messages)


def activity_start_time(fit_bytes: bytes) -> Optional[datetime]:
    """Start time of the recording (UTC), from the session or file_id message."""
    return _start_time(_decode(fit_bytes))


def _start_time(messages: dict) -> Optional[datetime]:
    for session in messages.get("session_mesgs", []):
        if session.get("start_time"):
            return session["start_time"]
    for file_id in messages.get("file_id_mesgs", []):
        if file_id.get("time_created"):
            return file_id["time_created"]
    return None
