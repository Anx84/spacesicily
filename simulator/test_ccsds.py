"""
Checks for ccsds.py. Run:  python test_ccsds.py   (or: pytest)
"""
from datetime import timedelta

import ccsds
from config import MISSION_EPOCH, TC_APID


def test_crc_check_value():
    assert ccsds.crc16_ccitt(b"123456789") == 0x29B1


def test_cuc_round_trip():
    t = MISSION_EPOCH + timedelta(days=400, seconds=12.25)
    assert abs(ccsds.from_cuc(ccsds.to_cuc(t)) - (400 * 86400 + 12.25)) < 1 / 65536


def test_tm_header_fields():
    tm = ccsds.TmBuilder()
    t = MISSION_EPOCH + timedelta(seconds=100.5)
    p1 = ccsds.parse_tm(tm.build(100, 3, 25, b"\x00\x01\x02", t))
    p2 = ccsds.parse_tm(tm.build(100, 3, 25, b"", t))
    assert p1["apid"] == 100 and p1["service"] == 3 and p1["subtype"] == 25
    assert p1["length_ok"] and p1["crc_ok"] and p1["pus_version"] == 2
    assert p1["time_s"] == 100.5 and p1["data"] == b"\x00\x01\x02"
    assert (p1["seq_count"], p2["seq_count"]) == (0, 1)        # counts up per APID
    assert (p1["msg_counter"], p2["msg_counter"]) == (0, 1)    # counts up per (service, subtype)


def test_tc_round_trip():
    raw = ccsds.build_tc(TC_APID, 17, 1, seq_count=5)
    tc = ccsds.parse_tc(raw, TC_APID)
    assert (tc.service, tc.subtype, tc.seq_count) == (17, 1, 5)
    assert tc.wants(ccsds.ACK_ACCEPTANCE) and tc.wants(ccsds.ACK_COMPLETION)
    assert not tc.wants(ccsds.ACK_START)
    assert tc.request_id == raw[:4]


def _rejected_with(raw, code):
    try:
        ccsds.parse_tc(raw, TC_APID)
    except ccsds.TcError as e:
        return e.code == code
    return False


def test_tc_rejections():
    good = ccsds.build_tc(TC_APID, 17, 1)
    corrupted = good[:-3] + bytes([good[-3] ^ 0xFF]) + good[-2:]
    assert _rejected_with(corrupted, ccsds.TcError.BAD_CRC)
    assert _rejected_with(good[:-1], ccsds.TcError.BAD_LENGTH)
    assert _rejected_with(ccsds.build_tc(TC_APID + 1, 17, 1), ccsds.TcError.WRONG_APID)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"ok  {name}")
