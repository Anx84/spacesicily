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
| `models/orbit.py` | Andrea | SGP4 orbit from the ConOps elements; sunlit/eclipse (DE421), latitude, longitude, altitude |
| `models/eps.py` | Andrea | Power: battery, solar array, switches (dummy values, physics in progress) |
| `test_obsw.py`, `test_orbit.py` | Andrea | Checks without Yamcs |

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
- **TC rejection codes** (sent in TM[1,2]): 1 bad length, 2 bad CRC, 3 not a TC, 4 no secondary header, 5 wrong PUS version, 6 wrong APID, 7 unknown command.
- **Housekeeping scheduling**: each packet has its own interval and a phase offset (EPS 0 s, ADCS 2 s, CDHS 4 s, THERMAL 5 s, COMMS 6 s, PAYLOAD 8 s), so packets never all fire together. Delaying the first packet instead would not help: periodic packets realign every 60 s, and after a reboot the ground needs data at once.

## Yamcs side

The Yamcs project (`../yamcs`) uses Yamcs's built-in PUS packet preprocessor and command postprocessor: packet times come from the spacecraft (CUC, implicit P-field 0x2E, epoch 2026-01-01) and CRCs are checked and added. The mission database is `yamcs/src/main/yamcs/mdb/xtce.xml`.

## Verification

- **TC/TM loop** (15 Dec 2026): TC_PING sent from Yamcs is accepted, answered with TM[1,1], TM[17,2], TM[1,7]; a corrupted TC is rejected with TM[1,2]; HK_EPS is decoded with units and limits.
- **Orbit model vs flight dynamics analysis** (17 Dec 2026): one simulated day gives 15 eclipses of 34.3 min every 95.8 min, matching SS1-FD-TN-001 (34.3 min, 95.65 min period, 15.05 orbits/day). First eclipse after the simulation start: 01:00:30 UTC.