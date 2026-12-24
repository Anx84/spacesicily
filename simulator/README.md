# SpaceSicily-1 spacecraft simulator

A Python program that behaves like the SpaceSicily-1 spacecraft. Yamcs talks to it over UDP exactly as it would talk to a ground station: telecommands in, telemetry out. Interface contract: SS1-TMTC-List Issue 1.0.

## System map

Every tick (0.1 s of real time) the simulator does the same four things: **commands in, physics, onboard software, telemetry out**.

```mermaid
flowchart LR
  subgraph GROUND["Ground: Yamcs"]
    OP["Operator sends a command"] --> MDBC["xtce.xml builds the bytes"]
    MDBC --> POST["Command postprocessor:<br/>length, sequence count, CRC"]
    PRE["Packet preprocessor:<br/>CRC check, CUC time"] --> MDBT["xtce.xml decodes:<br/>parameters, limits, alarms"]
  end
  subgraph SC["Spacecraft: simulator"]
    S1["1 Commands in<br/>obsw.handle_tc"] --> S2["2 Physics<br/>spacecraft.step"]
    S2 --> S3["3 Onboard software<br/>obsw.step"]
    S3 --> S4["4 Telemetry out<br/>pop_tm, link.send"]
  end
  POST -- "UDP 10025" --> S1
  S4 -- "UDP 10015" --> PRE
```

| Step | Where | What happens |
| --- | --- | --- |
| 1 Commands in | `obsw.handle_tc` | `parse_tc` checks the format; supported service and subtype; `_validate_function` checks service 8 data; accepted (TM[1,1]); `_execute` runs it (TM[1,7], or TM[1,8] if not executable now). Any rejection gives TM[1,2]. |
| 2 Physics | `models/` | Orbit, then thermal, EPS, payload, comms, ADCS, OBC. The mode's switch word drives power and temperatures. |
| 3 Onboard software | `obsw.step` | Battery protection first (FDIR: may switch units off, change mode and send an event, TM[5,x]), then each housekeeping packet that is due is packed (TM[3,25]), so the same tick already reports the new state. |
| 4 Telemetry out | `pop_tm`, `link.send` | Queued packets go to Yamcs; `ccsds.TmBuilder` adds headers, CUC time, sequence counts and CRC. |

Each file has one job: `ccsds.py` is the language (bytes and packets), `models/` the physics (what the spacecraft is), `obsw.py` the brain (what it decides), `config.py` the numbers, and `xtce.xml` the dictionary the ground uses to read and write the same packets.

## Files

| File | Who | What it does |
| --- | --- | --- |
| `config.py` | shared | Ports, APIDs, SIDs, housekeeping rates and offsets, mission epoch, simulation start, power and thermal model constants |
| `ccsds.py` | Claude | Builds TM packets and checks/decodes TC packets: CCSDS primary header, PUS-C secondary header, CUC time, CRC |
| `link.py` | Claude | UDP sockets to Yamcs; while `up` is false (out of contact) TM and TCs are lost and counted |
| `main.py` | Claude | Simulation clock and loop, speed factors, contact windows (AOS/LOS), failure injection (`--sa-fail`, `--sa-restore`) |
| `test_ccsds.py` | Claude | Checks for `ccsds.py` |
| `obsw.py` | Andrea | Onboard software: PUS services, modes, housekeeping, FDIR; its own state (mode, boot time, reboots, TC counters) reported in HK_CDHS |
| `models/` | Andrea | Physics: orbit, power, attitude, thermal, comms, payload |
| `models/orbit.py` | Andrea | SGP4 orbit from the ConOps elements; sunlit/eclipse (DE421), latitude, longitude, altitude; elevation, range and contact flag from the Sicily station |
| `models/eps.py` | Andrea | Power: energy balance of solar array, load and battery; state of charge, current, voltage; unit switches |
| `models/thermal.py` | Andrea | First-order thermal model of the solar panel and the battery; battery heater thermostat |
| `models/payload.py` | Andrea | Camera: power state from the EPS switch, detector temperature, image counters |
| `models/comms.py` | Andrea | UHF and S-band: transmitter state from the EPS switch, transmitter temperature, transfer counters, antenna deployment |
| `models/adcs.py` | Andrea | Attitude: mode, rates, reaction wheels, dipole magnetic field, sensor validity, GNSS position from the orbit |
| `models/obc.py` | Andrea | Onboard computer temperature (the only physical value in HK_CDHS) |
| `test_obsw.py`, `test_orbit.py`, `test_thermal.py`, `test_payload.py`, `test_comms.py`, `test_adcs.py`, `test_modes.py`, `test_fdir.py`, `test_failure.py`, `test_contacts.py` | Andrea | Checks without Yamcs |

## Run

```
python test_ccsds.py          # all lines must say ok
python main.py                # default speed: 60, link up only during Sicily passes
python main.py --speed 1      # real time
python main.py --speed 100 --pass-speed 5
                              # fast between passes, slower during a pass
python main.py --always-up    # ignore contact windows (development only)
python main.py --speed 30 --sa-fail 5 0 --sa-restore 130
                              # solar array lost 5 sim minutes after start, repaired at 130
```

Start Yamcs first. The simulator then answers TC_PING and TC_SET_MODE and sends all six housekeeping packets: HK_EPS and HK_ADCS every 10 s, HK_CDHS, HK_COMMS and HK_PAYLOAD every 30 s, HK_THERMAL every 60 s.

## Decisions taken in the plumbing

- **PUS-C** headers. TM secondary header: version, time status, service, subtype, message counter, destination ID, then time. TC secondary header: version, acknowledgement flags, service, subtype, source ID.
- **Time**: CUC, 4 bytes of seconds + 2 bytes of 1/65536 s, counted from `MISSION_EPOCH` (1 Jan 2026 UTC). Leap seconds are ignored.
- **CRC**: CRC-16-CCITT (polynomial 0x1021, start 0xFFFF) on every packet, TM and TC.
- **Sequence counts**: one 14-bit counter per APID. **Message type counter**: one per (service, subtype).
- **TC APID**: 99. Not in the TM/TC list Issue 1.0; to add in Issue 1.1.
- **TC rejection codes** (sent in TM[1,2]): 1 bad length, 2 bad CRC, 3 not a TC, 4 no secondary header, 5 wrong PUS version, 6 wrong APID, 7 unknown command, 8 unknown function, 9 invalid argument. All acceptance failures share one numbering, so the ground can always tell them apart.
- **TC completion failure codes** (sent in TM[1,8]), a separate list: 1 illegal transition, 2 power inhibit (payload mode requested while the payload is inhibited), 3 battery low (SAFE to NOMINAL below 90 % charge).
- **Event reports** (TM[5,x], APID 110): the subtype is the severity (1 informative, 2 low, 3 medium, 4 high); data = event ID (2 bytes) + one value (32-bit float), whose meaning depends on the event. Event IDs: 1 SAFE entry (high), 2 payload off (medium); both carry the state of charge in %. Not in TM/TC list Issue 1.0; to add in Issue 1.1.
- **TC[8,1] "perform a function" layout**: application data = function ID (1 byte) followed by the function's arguments in a fixed order. SET_MODE has function ID 1 and one argument, the target mode (1 byte), so its data is exactly 2 bytes. Function IDs, this layout and the new failure codes are not in TM/TC list Issue 1.0; to add in Issue 1.1.
- **Housekeeping scheduling**: each packet has its own interval and a phase offset (EPS 0 s, ADCS 2 s, CDHS 4 s, THERMAL 5 s, COMMS 6 s, PAYLOAD 8 s), so packets never all fire together. Delaying the first packet instead would not help: periodic packets realign every 60 s, and after a reboot the ground needs data at once.

## Mode manager and command handling

A spacecraft mode is a named configuration: which units are powered and how the spacecraft points (from SS1-Power-Budget and the ConOps). Entering a mode applies that configuration through the EPS switches and the ADCS mode; the battery heater stays under its thermostat in every mode.

| Mode | Units on | Attitude |
| --- | --- | --- |
| SAFE | none (heater on thermostat) | SUN_POINT |
| NOMINAL | star tracker, GNSS, wheels | SUN_POINT |
| IMAGING | NOMINAL + camera | NADIR |
| DOWNLINK | NOMINAL + S-band transmitter | SUN_POINT |

Allowed `TC_SET_MODE` transitions (ConOps mode table): SAFE to NOMINAL only (by ground); NOMINAL to IMAGING, DOWNLINK or SAFE; IMAGING and DOWNLINK to NOMINAL or SAFE; DETUMBLE to SAFE. DETUMBLE is never a commandable target, and the database offers the operator only SAFE, NOMINAL, IMAGING and DOWNLINK. Modes are a Python `IntEnum` (`config.Mode`), so invalid values are rejected where commands enter the software and the rest of the code handles only valid modes.

Every telecommand goes through the same stages:

1. Format checks (`parse_tc`): failure gives TM[1,2].
2. Supported service and subtype: failure gives TM[1,2] unknown command.
3. Function and argument checks for service 8 (`_validate_function`): failure gives TM[1,2] unknown function or invalid argument.
4. Accepted: counted in `OBC_TC_ACC_CNT`, TM[1,1] if the ground asked for it.
5. Execution (`_execute`): a command that is valid but not executable in the current state, such as an illegal mode transition, fails with TM[1,8]; otherwise TM[1,7] if the ground asked for it.

Failure reports (TM[1,2], TM[1,8]) are always sent; success reports follow the acknowledgement flags.

## Battery protection (FDIR)

The onboard software protects the battery by itself, without waiting for a ground contact (most of the orbit is out of contact). At the start of every `obsw.step` it reads the state of charge and reacts **once** per threshold crossing:

| Charge | Onboard reaction | Report |
| --- | --- | --- |
| below 80 % | camera and S-band off; IMAGING or DOWNLINK fall back to NOMINAL; payload modes inhibited | event 2 PAYLOAD_OFF, medium severity |
| above 85 % again | payload inhibit lifted (silently) | none |
| below 70 % | SAFE mode (everything off except the heater thermostat) | event 1 SAFE_ENTRY, high severity |

Thresholds come from SS1-Power-Budget and are in `config.py`. Design decisions:

- **Hysteresis on the payload inhibit** (off at 80 %, released at 85 %): not in the power budget, added here. Without it, a charge hovering around 80 % would switch the payload off and on every few seconds and flood the ground with events; same reasoning as the heater thermostat.
- **Once per crossing**: each reaction is guarded by its own state (inhibit flag, "not already SAFE"), so a battery that stays low gives one event, not one per tick.
- **No automatic exit from SAFE**, as in the ConOps: only the ground brings the spacecraft out, and the software refuses to do it too early.
- **Command constraints**: the protection would be pointless if a command could undo it at once. `TC_SET_MODE` IMAGING or DOWNLINK while the payload is inhibited fails with TM[1,8] power inhibit; SAFE to NOMINAL below 90 % fails with TM[1,8] battery low (the minimum part of the ConOps "health check" before leaving SAFE). An illegal transition still reports illegal transition first, whatever the battery.
- Checks compare the **spacecraft** mode (`obsw.obc_mode`, `config.Mode`), never the attitude mode: both are small integers and SAFE (1) has the same number as SUN_POINT (1). See the bug list.

## Failure injection

`main.py --sa-fail MINUTES FACTOR` multiplies the solar array power by `FACTOR` from `MINUTES` of simulated time on (0 = total loss, 0.3 = lost strings or a stuck panel); `--sa-restore MINUTES` sets it back to 1. The factor (`eps.sa_factor`) lives only in the simulator: the onboard software never reads it and, like a real one, sees only the effects (array power, battery current, state of charge). FDIR works from symptoms, not causes.

Break-even: per orbit the array gives 11.0 W x 61.35 sunlit min = 11.25 Wh x factor, and NOMINAL uses 3.7 W x 95.65 min = 5.90 Wh (6.12 Wh with the heater's 8.8 min). Below a factor of about **0.52** (0.54 with the heater) the spacecraft loses energy every orbit even in NOMINAL: slowly, but it will end in SAFE.

## Contact windows

The spacecraft is reachable only while the Sicily station (37.225 N, 14.168 E, 350 m) sees it above 10 deg elevation: two to four passes a day, each up to about 8 minutes. The orbit model computes elevation and range every 10 s and `main.py` sets the link from the result. Out of contact, telemetry is lost and telecommands never reach the spacecraft, while the onboard software and the physics carry on.

- The geometry is computed in the simulator rather than read from `passes.csv`, so it follows any change of orbit or station; `passes.csv` is the independent reference used to verify it.
- `--pass-speed` sets a different clock speed during a pass, leaving time to operate. Above `--speed 100` a tick is longer than the 10 s orbit update, so AOS and LOS are detected late; the simulator prints a warning.

## Models

All models run on every simulation step with the step length `dt`; the onboard software samples them on its own housekeeping schedule. Models never build packets or decide modes.

- **Orbit** (`orbit.py`): SGP4 from the ConOps elements (550 km, sun-synchronous, LTDN 10:30), recomputed every 10 simulated seconds (`ORBIT_UPDATE_S`). Gives sunlit/eclipse (DE421 ephemeris), latitude, longitude and altitude above the WGS84 ellipsoid (altitude varies by about 20 km around the orbit because the Earth is flattened).
- **Power** (`eps.py`): energy balance `(P_sa - P_load) x dt / 3600` in Wh, on a 38 Wh battery, from SS1-Power-Budget.
  - Solar array: 11.0 W in sunlight (11.30 Wh per orbit over the 61.35 sunlit minutes), 0 W in eclipse. Body-mounted panels, attitude not yet modelled.
  - Load: 1.3 W always on (onboard computer, EPS board, UHF receiver, ADCS computer) plus each unit whose bit is set in `EPS_SW_STATES` (camera 5.0, S-band 10.0, star tracker 1.0, GNSS 0.8, heater 1.5, wheels 0.6 W).
  - Battery: state of charge clamped to 0-100 %; when full, surplus array power is not used and the battery current is 0. Voltage from a lookup table (6.0 V at 0 % to 8.25 V at 100 %, two Li-ion cells, charged to about 4.1 V per cell to extend battery life).
- **Thermal** (`thermal.py`): each temperature relaxes towards an equilibrium value, `T += (T_eq - T) x dt / tau`.
  - Solar panel: equilibrium +70 C in sunlight, -45 C in eclipse, tau 900 s.
  - Battery: equilibrium +20 C in sunlight, -15 C in eclipse (+40 C added while the heater is on), tau 3600 s.
  - Heater thermostat with hysteresis: on below 5 C, off above 8 C. The heater state drives bit 4 of `EPS_SW_STATES`, so its 1.5 W appears in the power load.
- **Payload** (`payload.py`): the camera is on exactly when bit 0 of `EPS_SW_STATES` is set, so the payload can never report a state different from the power switch. The detector temperature follows the same first-order law: equilibrium +15 C with the camera off, +40 C with it on, tau 300 s. Image count and last image ID stay at 0 until image capture commands are implemented.
- **Communications** (`comms.py`): the S-band transmitter is on exactly when bit 1 of `EPS_SW_STATES` is set. Its temperature follows the first-order law: equilibrium +15 C off, +55 C on, tau 240 s (a power amplifier heats quickly). UHF transceiver temperature is a constant 20 C; transfer counters stay at 0 until the S-band dump command is implemented; the UHF antenna is reported as deployed (the simulation starts after early operations).
  - **UHF signal strength** (`COM_UHF_RSSI`): the ground station's uplink as received on board, from a free-space link budget. During a pass, `RSSI = 40 dBm (10 W) + 12 dBi (tracking Yagi) + 0 dBi (spacecraft) - 5 dB (losses) - FSPL`, with `FSPL = 20 log10(range km) + 20 log10(437 MHz) + 32.44`. Out of contact it reads the noise floor, -130 dBm. Frequency, transmitter power and antenna gains are design assumptions, not yet in the ConOps.
  - **Simplifications**: the deployable dipole is modelled as isotropic (its real pattern needs the full 3D attitude); atmospheric, polarization and pointing losses are a fixed 5 dB; the UHF transmitter's 2.5 W during a pass (SS1-Power-Budget) is not yet in the power load.
  - The noise floor is below the -120 dBm alarm limit. Live telemetry never shows it, because nothing is received out of contact, but stored housekeeping will: when packet stores (PUS 15) exist, the limit must apply only during a pass.
- **Attitude** (`adcs.py`): the attitude mode is SUN_POINT by default (DETUMBLE, SUN_POINT, NADIR are sent as one byte and shown by name in Yamcs).
  - Body rate depends on the mode: about 0.01 deg/s when holding the Sun, 0.063 deg/s in NADIR, which is the orbital rate (360 deg per 95.65 min orbit) needed to keep the camera pointing down.
  - Magnetic field from a dipole model driven by the orbit latitude: north component `B0 cos(lat)`, down component `2 B0 sin(lat)`, east component 0, with B0 = 23 500 nT (Earth's equatorial surface field scaled to 550 km). Simplifications: the field is given in the local north-east-down frame, not the spacecraft body frame, and the magnetic axis is assumed aligned with the spin axis (it is tilted about 10 deg).
  - Star tracker solution and GNSS fix are valid exactly when their power switches (bits 2 and 3 of `EPS_SW_STATES`) are on.
  - GNSS latitude, longitude and altitude are copied from the orbit model. Attitude error (0.3 deg), Sun angle (5 deg) and reaction wheel speeds (+1500, -800, +300 rpm, signed 16-bit) are constants for now.
- **Onboard computer** (`obc.py` and `obsw.py`): most of HK_CDHS describes the onboard software itself, so it comes from `obsw.py`, not from a physics model. Only the onboard computer temperature is modelled (first-order law: +30 C in sunlight, +15 C in eclipse, tau 1800 s).
  - **Onboard time and uptime** are computed from two different starting points: onboard time (`OBC_OBT`) counts seconds since the mission epoch, 1 Jan 2026, the same counter as the CUC time in every packet header; uptime counts from the last boot. After a reboot, uptime returns to 0 while onboard time keeps counting, so timestamps stay correct.
  - **Time source** is GNSS while the GNSS receiver has a fix, FREE_RUNNING otherwise.
  - **TC counters**: a telecommand is counted as accepted at the PUS acceptance point (after all checks pass), whether or not the ground asked for the acceptance report; every TM[1,2] counts as rejected. Accepted + rejected = all telecommands received.
  - The spacecraft mode in HK_CDHS is the mode manager's (`obsw.obc_mode`). Reboot count 0 and reset cause POWER_ON are fixed until reboot handling exists; memory, schedule and packet store values are placeholders until images, PUS 11 and PUS 15 are implemented. Enumerations are defined in `config.py` and mirrored exactly in the mission database.

## Yamcs side

The Yamcs project (`../yamcs`) uses Yamcs's built-in PUS packet preprocessor and command postprocessor: packet times come from the spacecraft (CUC, implicit P-field 0x2E, epoch 2026-01-01) and CRCs are checked and added. The mission database is `yamcs/src/main/yamcs/mdb/xtce.xml`.

- **Event reports** are decoded into `EV_ID` (enumeration) and `EV_VALUE` by the `EVENT_Report` container. Yamcs's `PusEventDecoder` service also turns each one into a Yamcs event on the Events page: the event name comes from `EV_ID`, the message from a template in `etc/ss1-events.yaml` (for example "FDIR: SAFE mode entered, battery SoC 70.0 %"), and the PUS subtype gives the severity (3 = DISTRESS, 4 = CRITICAL). Template keys are the enumeration labels, not the numbers.
- **Mission time = simulator time**: `SimulationTimeService` with speed 0, and `updateSimulationTime: true` on the TM link, so the Yamcs clock jumps to the generation time of each TM packet. Plots, events and archive ranges ("last hour") then follow the simulated 2027 dates at any simulator speed. Until the first packet arrives, Yamcs shows a 1970 date. Every simulator run starts at the same time, so delete `yamcs-data` (with Yamcs stopped) between runs.

## Verification

- **TC/TM loop** (15 Dec 2026): TC_PING sent from Yamcs is accepted, answered with TM[1,1], TM[17,2], TM[1,7]; a corrupted TC is rejected with TM[1,2]; HK_EPS is decoded with units and limits.
- **Orbit model vs flight dynamics analysis** (17 Dec 2026): one simulated day gives 15 eclipses of 34.3 min every 95.8 min, matching SS1-FD-TN-001 (34.3 min, 95.65 min period, 15.05 orbits/day). First eclipse after the simulation start: 01:00:30 UTC.
- **Power model vs power budget** (19 Dec 2026): with star tracker, GNSS and wheels on (load 3.7 W), each eclipse draws -0.45 A and lowers the state of charge from 100 % to 94.4 % (minimum voltage 8.15 V); charging at +0.89 A refills the battery in about 17 minutes. Same order as SS1-Power-Budget (5.0 % depth of discharge per eclipse in NOMINAL, with a lower average load).
- **Thermal model** (19 Dec 2026): over one simulated day, after the start-up transient, the solar panel swings between -33.7 and +69.1 C and the battery stays between 5.0 and 15.7 C. The heater runs 8.8 min per orbit, almost entirely in eclipse, matching the 10 min per orbit assumed in SS1-Power-Budget; while it runs, `EPS_PWR_CONS` rises from 3.7 to 5.2 W.
- **Payload model** (19 Dec 2026): with the camera switched on, the detector warms from 15 C to 39.5 C in 20 minutes, matching `40 - 25 e^(-t/300)` (which puts the 30 C warning at about 4.6 minutes and the 35 C alarm at about 8 minutes). In Yamcs, the chart shows the same curve and the crossing raised a `PL_DET_TEMP` alarm. With the camera on, the load rises by 5 W. A normal imaging session (5 min per orbit in SS1-Power-Budget) ends just as the warning is reached.
- **Communications model** (20 Dec 2026): with the S-band transmitter on for a 6-minute downlink, its temperature rises from 15 C to 46.2 C, matching `55 - 40 e^(-t/240)` (46.1 C); the 50 C warning would only be reached after about 8.3 minutes. The power load rises by 10 W, from 3.7 to 13.7 W. Checked in Yamcs.
- **Attitude model** (20 Dec 2026): over one orbit the magnetic field matches the dipole formula: `MAG_Z` reaches +/-46 592 nT (formula 2 x 23 500 x sin 82.4 deg = 46 588 nT) and `MAG_X` falls from 23 500 nT over the equator to 3 088 nT at the orbit's highest latitude (formula 3 104 nT). GNSS altitude stays between 552 and 579 km, the range coming from the Earth's flattening (about 21 km equator to pole) and the small radius variations in the SGP4 orbit; it never approaches the 530 km warning. In Yamcs, `GNSS_LAT` swings between +82.4 and -82.4 deg half an orbit apart, `ADCS_MODE` shows SUN_POINT by name and reaction wheel 2 decodes as -800 rpm (signed two's complement).
- **Onboard computer and software state** (21 Dec 2026): at the simulation start `OBC_OBT` is 31 536 000 s, exactly 365 days after the mission epoch, and equals `PUS_OBT_Coarse` in the same packet's header (two independent paths to the same number). Uptime and onboard time stay consistent (uptime 15 420 s when onboard time is 31 551 420 s). Three pings from Yamcs give 3 accepted and 0 rejected; in `test_obsw.py` a good ping, a corrupted ping and an unsupported command give 1 accepted and 2 rejected. The time source reads GNSS with the receiver on and FREE_RUNNING after it is switched off. Mode, reset cause and packet store states are shown by name in Yamcs.
- **Mode manager** (22 Dec 2026): in `test_modes.py`, SET_MODE IMAGING gives TM[1,1] and TM[1,7] and the mode becomes IMAGING; DOWNLINK straight from IMAGING gives TM[1,1] and TM[1,8] code 1 (illegal transition) with the mode unchanged; an unknown function gives TM[1,2] code 8 and an invalid mode TM[1,2] code 9, both with the mode unchanged. Each report carries the request ID of its own command. In Yamcs, TC_SET_MODE offers the target mode as a list; IMAGING switches the camera on, the attitude to NADIR and the load to 8.7 W; the illegal transition produces a TM_1_8 decoded as ILLEGAL_TRANSITION; NOMINAL, SAFE and back to NOMINAL all execute.
- **Battery protection and failure injection** (23 Dec 2026): with the charge forced below the thresholds in `test_fdir.py`, IMAGING falls back to NOMINAL with the camera off and one PAYLOAD_OFF event, then SAFE with all switches off and one SAFE_ENTRY event; 20 further steps give no repeated events. SAFE to NOMINAL at 69 % gives TM[1,8] battery low, at 92 % TM[1,7]; IMAGING with the payload inhibited gives TM[1,8] power inhibit. In `test_failure.py`, with the array failed (factor 0) from 95 % in IMAGING, PAYLOAD_OFF comes after 39.2 min and SAFE_ENTRY after 98.3 min (predicted 39 and 100 min: 5.7 Wh at 8.7 W, then 3.8 Wh at 3.7 W); with the array restored the charge recovers, the inhibit lifts at 85 % and the spacecraft stays in SAFE. In Yamcs (`--sa-fail 5 0 --sa-restore 130`, IMAGING commanded from the ground): the charge falls at about 9 W, then 3.5 W after the payload cut, the two events appear on the Events page as DISTRESS and CRITICAL, SAFE to NOMINAL is refused as BATTERY_LOW until the restored array brings the charge above 90 %, then accepted.

  ![State of charge during the solar array failure scenario](../docs/img/fdir-battery-soc.png)

  ![FDIR events in Yamcs](../docs/img/fdir-events.png)

- **Contact windows and link budget** (24 Dec 2026): in `test_contacts.py` the three passes of 1 January match `passes.csv` (AOS and LOS 1 to 9 s late, never early, as expected from a 10 s sampling; maximum elevations 70.5, 28.1 and 17.9 deg against 70.6, 28.1 and 17.9). RSSI is -93.6 dBm at 588 km (top of pass 1), -101.1 dBm at best in the lowest pass and -103.3 dBm at 10 deg elevation, 6.6 dB above the -110 dBm warning.

  ![UHF signal strength during the first pass](../docs/img/contact-rssi-pass1.png)

- **A failure nobody saw** (24 Dec 2026, `--speed 100 --pass-speed 5 --sa-fail 600 0`): the solar array fails at 10:00, eight minutes after the end of pass 1. At the next pass (20:27) the spacecraft is already in SAFE with 41.9 % charge and no array power, and both FDIR events are missing: they were sent while the link was down. The ground sees only the effect, not when or in what order it happened. A ping sent out of contact is lost as well (`OBC_TC_ACC_COUNT` stays at 1 after two pings). Yamcs reports the gap as sequence count jumps: HK_EPS goes from 3554 to 7367, 3812 missing packets, which at one every 10 s is the 10 h 35 min between the passes. This is the case for packet stores (PUS 15).

  ![Events page at the second pass: only sequence count jumps, no FDIR events](../docs/img/contact-events-lost.png)

  ![State of charge, visible only during passes](../docs/img/contact-soc-gaps.png)

- **Bugs found by checking telemetry against predictions, all fixed**: a reversed bit order between the packed switch word and the load table (load was 6.8 W instead of 3.7 W, eclipse depth of discharge 10 % instead of 5.6 %); 1-bit database types for booleans sent as full bytes, so `EPS_SUNLIT` and `TH_HEATER_ON` always decoded as false (now 8 bits, matching `?` in `struct.pack`); a copy-paste slip that advanced the payload's housekeeping due time inside the comms block, flooding HK_COMMS and starving HK_PAYLOAD; the time source computed once at start-up, before any model had run, so it always read FREE_RUNNING. The last one passed its first test because the test checked only the final state: tests of a change now check the value both before and after. The battery protection first compared the attitude mode with the spacecraft modes (both stored as small integers, compared through `int()`): it never left IMAGING when the payload was cut, and from NOMINAL (attitude SUN_POINT = 1 = SAFE) it would never have entered SAFE at all. Printing the mode by name, next to the switch word, exposed the contradiction (IMAGING with the camera off).
