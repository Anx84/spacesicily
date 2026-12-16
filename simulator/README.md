# SpaceSicily-1 spacecraft simulator

A Python program that behaves like the SpaceSicily-1 spacecraft. Yamcs talks to it over UDP exactly as it would talk to a ground station: telecommands in, telemetry out. Interface contract: SS1-TMTC-List Issue 1.0.

## Files

| File | Who | What it does |
| --- | --- | --- |
| `config.py` | shared | Ports, APIDs, SIDs, housekeeping rates, mission epoch, simulation start |
| `ccsds.py` | Claude | Builds TM packets and checks/decodes TC packets: CCSDS primary header, PUS-C secondary header, CUC time, CRC |
| `link.py` | Claude | UDP sockets to Yamcs; `up` flag to simulate being out of contact |
| `main.py` | Claude | Simulation clock and loop, speed factor |
| `test_ccsds.py` | Claude | Checks for `ccsds.py` |
| `obsw.py` | Andrea | Onboard software: PUS services, modes, housekeeping, FDIR |
| `models/` | Andrea | Physics: orbit, power, attitude, thermal, comms, payload |

## Run

```
python test_ccsds.py          # all lines must say ok
python main.py                # real time
python main.py --speed 60     # 1 simulated minute per real second
```

Start Yamcs first. Until `obsw.py` is filled in, the simulator counts incoming TCs but sends no TM.

## Decisions taken in the plumbing

- **PUS-C** headers. TM secondary header: version, time status, service, subtype, message counter, destination ID, then time. TC secondary header: version, acknowledgement flags, service, subtype, source ID.
- **Time**: CUC, 4 bytes of seconds + 2 bytes of 1/65536 s, counted from `MISSION_EPOCH` (1 Jan 2026 UTC). Leap seconds are ignored.
- **CRC**: CRC-16-CCITT (polynomial 0x1021, start 0xFFFF) on every packet, TM and TC.
- **Sequence counts**: one 14-bit counter per APID. **Message type counter**: one per (service, subtype).
- **TC APID**: 99. Not in the TM/TC list Issue 1.0; to add in Issue 1.1.
- **TC rejection codes** (sent in TM[1,2]): 1 bad length, 2 bad CRC, 3 not a TC, 4 no secondary header, 5 wrong PUS version, 6 wrong APID.
- **Housekeeping scheduling** introduced a phase offset to send TM data from each subsystem without overlapping.

## Yamcs side (week 1)

The quickstart project's preprocessor ignores the secondary header and stamps packets with the arrival time. For SpaceSicily-1, the Yamcs project will use Yamcs's own PUS packet preprocessor and command postprocessor, so that packet times come from the spacecraft and CRCs are checked and added.
