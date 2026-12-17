"""
SpaceSicily-1 simulator configuration.

Every number that is a mission decision lives here, so the rest of the code
never hard-codes it. Values come from SS1-TMTC-List Issue 1.0 unless noted.
"""
from datetime import datetime, timezone

# --- Link to Yamcs (same ports as the Yamcs quickstart project) -------------
TM_HOST = "127.0.0.1"   # where Yamcs listens for telemetry
TM_PORT = 10015         # Yamcs link "udp-in"
TC_HOST = "127.0.0.1"   # where the simulator listens for telecommands
TC_PORT = 10025         # Yamcs link "udp-out" sends here

# --- Time ---------------------------------------------------------------------
# Onboard time (OBC_OBT) counts seconds from this epoch.
# Simplification: leap seconds are ignored (onboard time is treated as UTC).
MISSION_EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)

# --- APIDs (TM/TC list, Packets tab) -----------------------------------------
APID = {
    "HK_EPS": 100,
    "HK_ADCS": 101,
    "HK_CDHS": 102,
    "HK_COMMS": 103,
    "HK_PAYLOAD": 104,
    "HK_THERMAL": 105,
    "EVENTS": 110,
    "TC_VERIFICATION": 111,
    "STORE_STATUS": 112,
    "TIME_REPORT": 113,
}

# APID that telecommands are addressed to (the onboard computer).
# NOTE: not in TM/TC list Issue 1.0 -> candidate for Issue 1.1.
TC_APID = 99

# Housekeeping structure IDs (SID), default intervals and offsets in seconds.
HK_SID = {"HK_EPS": 1, "HK_ADCS": 2, "HK_CDHS": 3, "HK_COMMS": 4, "HK_PAYLOAD": 5, "HK_THERMAL": 6}
HK_INTERVAL_S = {"HK_EPS": 10, "HK_ADCS": 10, "HK_CDHS": 30, "HK_COMMS": 30, "HK_PAYLOAD": 30, "HK_THERMAL": 60}
HK_OFFSET_S = {"HK_EPS": 0, "HK_ADCS":2, "HK_CDHS":4, "HK_COMMS":6, "HK_PAYLOAD":8, "HK_THERMAL":5}

# --- Simulation clock ---------------------------------------------------------
SIM_START = datetime(2027, 1, 1, tzinfo=timezone.utc)  # same start as the coverage analysis
TICK_REAL_S = 0.1    # real seconds between loop iterations
DEFAULT_SPEED = 60.0  # simulated seconds per real second (1 = real time)
ORBIT_UPDATE_S = 10  # [s] interval btw orbit updates (sunlit/eclipse for the EPS model)
