"""
CCSDS Space Packets with PUS-C headers (ECSS-E-ST-70-41C).

This module only turns Python values into bytes and back. It knows nothing
about the spacecraft: no modes, no parameters, no physics.

Layout of a TM packet (byte offsets):

     0-5   primary header (6 bytes)
             version (3 bits) = 0 | type (1 bit) = 0 for TM | sec. header flag (1) = 1 | APID (11)
             sequence flags (2) = 0b11 "standalone" | sequence count (14)
             packet data length (16) = (total length - 7)
     6     PUS version (4 bits) = 2 | spacecraft time reference status (4) = 0
     7     service type
     8     message subtype
     9-10  message type counter
    11-12  destination ID (0 = ground)
    13-18  time: CUC, 4 bytes coarse seconds + 2 bytes fine (1/65536 s) since MISSION_EPOCH
    19..   source data (the parameters)
    last 2 packet error control: CRC-16-CCITT over everything before it

Layout of a TC packet:

     0-5   primary header, type bit = 1
     6     PUS version (4 bits) = 2 | acknowledgement flags (4 bits)
     7     service type
     8     message subtype
     9-10  source ID (who sent it; 0 = ground)
    11..   application data (the arguments)
    last 2 CRC-16-CCITT
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from datetime import datetime

from config import MISSION_EPOCH

PRIMARY_HEADER_LEN = 6
TM_SEC_HEADER_LEN = 13          # 1 + 1 + 1 + 2 + 2 + 6 (time)
TC_SEC_HEADER_LEN = 5           # 1 + 1 + 1 + 2
CRC_LEN = 2
PUS_VERSION = 2                 # 2 = PUS-C
SEQ_FLAGS_STANDALONE = 0b11
MAX_SEQ_COUNT = 0x3FFF          # 14 bits

# Acknowledgement flags in a TC: which PUS 1 reports ground wants back.
ACK_ACCEPTANCE = 0b0001
ACK_START = 0b0010
ACK_PROGRESS = 0b0100
ACK_COMPLETION = 0b1000


# ----------------------------------------------------------------------------
# Checksum
# ----------------------------------------------------------------------------
def crc16_ccitt(data: bytes) -> int:
    """CRC-16-CCITT as ECSS uses it: polynomial 0x1021, start value 0xFFFF.

    Check value: crc16_ccitt(b"123456789") == 0x29B1.
    """
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


# ----------------------------------------------------------------------------
# Time: CUC (CCSDS Unsegmented time Code), 4 coarse + 2 fine bytes
# ----------------------------------------------------------------------------
def to_cuc(t: datetime) -> bytes:
    """Encode a UTC datetime as seconds since MISSION_EPOCH (6 bytes)."""
    seconds = (t - MISSION_EPOCH).total_seconds()
    if seconds < 0:
        raise ValueError("time is before the mission epoch")
    coarse = int(seconds)
    fine = int(round((seconds - coarse) * 65536))
    if fine == 65536:            # rounding reached the next second
        coarse, fine = coarse + 1, 0
    return struct.pack(">IH", coarse, fine)


def from_cuc(data: bytes) -> float:
    """Decode 6 CUC bytes into seconds since MISSION_EPOCH."""
    coarse, fine = struct.unpack(">IH", data[:6])
    return coarse + fine / 65536


# ----------------------------------------------------------------------------
# Primary header
# ----------------------------------------------------------------------------
def _primary_header(is_tc: bool, apid: int, seq_count: int, data_field_len: int) -> bytes:
    """Build the 6-byte primary header.

    data_field_len: bytes after the primary header (secondary header + data + CRC).
    The CCSDS length field stores that number minus 1.
    """
    if not 0 <= apid <= 0x7FF:
        raise ValueError(f"APID {apid} does not fit in 11 bits")
    word1 = (0 << 13) | (int(is_tc) << 12) | (1 << 11) | apid
    word2 = (SEQ_FLAGS_STANDALONE << 14) | (seq_count & MAX_SEQ_COUNT)
    return struct.pack(">HHH", word1, word2, data_field_len - 1)


# ----------------------------------------------------------------------------
# Telemetry: building packets the spacecraft sends
# ----------------------------------------------------------------------------
class TmBuilder:
    """Builds TM packets and keeps the counters that must increase per packet.

    One instance for the whole spacecraft. It remembers:
      - the CCSDS sequence count, separately for each APID (Yamcs warns on gaps);
      - the PUS message type counter, separately for each (service, subtype).
    """

    def __init__(self) -> None:
        self._seq: dict[int, int] = {}
        self._msg_counter: dict[tuple[int, int], int] = {}

    def build(self, apid: int, service: int, subtype: int, data: bytes, t: datetime,
              destination: int = 0) -> bytes:
        seq = self._seq.get(apid, 0)
        self._seq[apid] = (seq + 1) & MAX_SEQ_COUNT

        key = (service, subtype)
        counter = self._msg_counter.get(key, 0)
        self._msg_counter[key] = (counter + 1) & 0xFFFF

        sec_header = struct.pack(">BBBHH", (PUS_VERSION << 4) | 0, service, subtype, counter, destination)
        sec_header += to_cuc(t)

        data_field_len = len(sec_header) + len(data) + CRC_LEN
        packet = _primary_header(False, apid, seq, data_field_len) + sec_header + data
        return packet + struct.pack(">H", crc16_ccitt(packet))


# ----------------------------------------------------------------------------
# Telecommands: reading packets the ground sends
# ----------------------------------------------------------------------------
class TcError(Exception):
    """A TC failed the checks. `code` goes into the TM[1,2] acceptance failure report."""

    # Failure codes (our own numbering; listed in the simulator README)
    BAD_LENGTH = 1
    BAD_CRC = 2
    NOT_A_TC = 3
    NO_SEC_HEADER = 4
    BAD_PUS_VERSION = 5
    WRONG_APID = 6
    UNKNOWN_COMMAND = 7
    UNKNOWN_FUNCTION = 8
    INVALID_ARGUMENT = 9

    def __init__(self, code: int, message: str, request_id: bytes = b"\x00\x00\x00\x00"):
        super().__init__(message)
        self.code = code
        self.request_id = request_id


@dataclass
class TcPacket:
    apid: int
    seq_count: int
    ack_flags: int
    service: int
    subtype: int
    source_id: int
    app_data: bytes
    request_id: bytes = field(repr=False)   # first 4 bytes of the TC, echoed in every PUS 1 report

    def wants(self, flag: int) -> bool:
        """True if ground asked for this verification report (ACK_* constants)."""
        return bool(self.ack_flags & flag)


def parse_tc(raw: bytes, expected_apid: int | None = None) -> TcPacket:
    """Check a received TC and split it into its fields.

    Raises TcError when the packet must be rejected. The onboard software
    turns that into a TM[1,2] "acceptance failure" report.
    """
    request_id = raw[:4] if len(raw) >= 4 else b"\x00\x00\x00\x00"
    min_len = PRIMARY_HEADER_LEN + TC_SEC_HEADER_LEN + CRC_LEN
    if len(raw) < min_len:
        raise TcError(TcError.BAD_LENGTH, f"TC too short: {len(raw)} bytes", request_id)

    word1, word2, length = struct.unpack(">HHH", raw[:6])
    if length + 7 != len(raw):
        raise TcError(TcError.BAD_LENGTH, f"length field says {length + 7} bytes, got {len(raw)}", request_id)

    received_crc = struct.unpack(">H", raw[-2:])[0]
    if crc16_ccitt(raw[:-2]) != received_crc:
        raise TcError(TcError.BAD_CRC, "checksum mismatch", request_id)

    if not (word1 >> 12) & 1:
        raise TcError(TcError.NOT_A_TC, "type bit says TM", request_id)
    if not (word1 >> 11) & 1:
        raise TcError(TcError.NO_SEC_HEADER, "no secondary header", request_id)

    apid = word1 & 0x7FF
    if expected_apid is not None and apid != expected_apid:
        raise TcError(TcError.WRONG_APID, f"APID {apid}, expected {expected_apid}", request_id)

    version_ack, service, subtype, source_id = struct.unpack(">BBBH", raw[6:11])
    if version_ack >> 4 != PUS_VERSION:
        raise TcError(TcError.BAD_PUS_VERSION, f"PUS version {version_ack >> 4}", request_id)

    return TcPacket(
        apid=apid,
        seq_count=word2 & MAX_SEQ_COUNT,
        ack_flags=version_ack & 0x0F,
        service=service,
        subtype=subtype,
        source_id=source_id,
        app_data=raw[11:-2],
        request_id=request_id,
    )


def build_tc(apid: int, service: int, subtype: int, app_data: bytes = b"", seq_count: int = 0,
             ack_flags: int = ACK_ACCEPTANCE | ACK_COMPLETION, source_id: int = 0) -> bytes:
    """Build a TC the way the ground would. Used by the tests and by quick manual checks
    without Yamcs; in normal use Yamcs builds the TCs."""
    sec_header = struct.pack(">BBBH", (PUS_VERSION << 4) | ack_flags, service, subtype, source_id)
    data_field_len = len(sec_header) + len(app_data) + CRC_LEN
    packet = _primary_header(True, apid, seq_count, data_field_len) + sec_header + app_data
    return packet + struct.pack(">H", crc16_ccitt(packet))


def parse_tm(raw: bytes) -> dict:
    """Split a TM packet into its header fields (for tests and debugging)."""
    word1, word2, length = struct.unpack(">HHH", raw[:6])
    version, service, subtype, counter, destination = struct.unpack(">BBBHH", raw[6:13])
    return {
        "apid": word1 & 0x7FF,
        "seq_count": word2 & MAX_SEQ_COUNT,
        "length_ok": length + 7 == len(raw),
        "crc_ok": crc16_ccitt(raw[:-2]) == struct.unpack(">H", raw[-2:])[0],
        "pus_version": version >> 4,
        "service": service,
        "subtype": subtype,
        "msg_counter": counter,
        "destination": destination,
        "time_s": from_cuc(raw[13:19]),
        "data": raw[19:-2],
    }
