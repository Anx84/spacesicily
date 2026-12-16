# SS1 TM/TC List

SpaceSicily-1 telemetry and telecommand list, Issue 1.0, baselined 12 December 2026 after review (all nine review findings closed). Live version: the "SS1 TM/TC List" sheet; spreadsheet copy: `SS1-TMTC-List.xlsx`. This issue is the interface contract for the simulator and the Yamcs mission database; later changes go into Issue 1.1 onward with a change note.

## Telemetry

| Mnemonic | Description | Subsystem | Unit | Type | Packet | Warning low | Warning high | Alarm low | Alarm high | Valid range | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EPS_BATT_V | Battery voltage | EPS | V | float | HK_EPS | 7 | 8.3 | 6.6 | 8.4 | 6.0 to 8.4 | 2-cell Li-ion pack; Low Warnig and Alarm triggers only when Voltage crosses tolerated mission thresholds |
| EPS_BATT_I | Battery current (+ charging, - discharging) | EPS | A | float | HK_EPS |  |  | -2.75 | 2.75 | -3 to 3 |  |
| EPS_BATT_SOC | Battery state of charge | EPS | % | float | HK_EPS | 80 |  | 70 |  | 0 to 100 | Warning = payload-off threshold, alarm = SAFE threshold (power budget) |
| EPS_BATT_T | Battery temperature | EPS | °C | float | HK_EPS | 2 | 40 | 0 | 45 | -20 to 60 | No charging below 0 °C |
| EPS_SA_PWR | Solar array power, all faces | EPS | W | float | HK_EPS |  |  |  |  | 0 to 15 | 0 in eclipse |
| EPS_SUNLIT | Spacecraft in sunlight | EPS |  | bool | HK_EPS |  |  |  |  | true / false | From solar current; used to cross-check eclipse predictions |
| EPS_PWR_CONS | Total power consumption | EPS | W | float | HK_EPS |  | 19 |  | 20 | 0 to 32 |  |
| EPS_SW_STATES | Unit power switches, one bit per unit | EPS |  | uint16 | HK_EPS |  |  |  |  | bitfield | Bits: camera, S-band, star tracker, GNSS, heater, reaction wheels |
| EPS_LCL_TRIPS | Current-limiter trips since reset | EPS |  | uint8 | HK_EPS |  | 1 |  |  | 0 to 255 | Any increase triggers an event |
| ADCS_MODE | Attitude mode | ADCS |  | enum | HK_ADCS |  |  |  |  | DETUMBLE, SUN_POINT, NADIR |  |
| ADCS_ATT_ERR | Attitude error (commanded vs measured) | ADCS | deg | float | HK_ADCS |  | 2 |  | 5 | 0 to 180 | Limits apply in NADIR only |
| ADCS_RATE | Body rotation rate (norm) | ADCS | deg/s | float | HK_ADCS |  | 0.5 |  | 2 | 0 to 20 | From gyro |
| ADCS_RW1_SPD | Reaction wheel 1 speed | ADCS | rpm | int16 | HK_ADCS | -5000 | 5000 | -5800 | 5800 | -6000 to 6000 | Near limit = momentum dump needed |
| ADCS_RW2_SPD | Reaction wheel 2 speed | ADCS | rpm | int16 | HK_ADCS | -5000 | 5000 | -5800 | 5800 | -6000 to 6000 |  |
| ADCS_RW3_SPD | Reaction wheel 3 speed | ADCS | rpm | int16 | HK_ADCS | -5000 | 5000 | -5800 | 5800 | -6000 to 6000 |  |
| ADCS_MAG_X | Magnetic field, X axis | ADCS | nT | float | HK_ADCS |  |  |  |  | -60000 to 60000 |  |
| ADCS_MAG_Y | Magnetic field, Y axis | ADCS | nT | float | HK_ADCS |  |  |  |  | -60000 to 60000 |  |
| ADCS_MAG_Z | Magnetic field, Z axis | ADCS | nT | float | HK_ADCS |  |  |  |  | -60000 to 60000 |  |
| ADCS_SUN_ANGLE | Angle between Sun and main solar panel normal | ADCS | deg | float | HK_ADCS |  | 30 |  | 60 | 0 to 180 | Limits apply in SUN_POINT only |
| ADCS_ST_VALID | Star tracker solution valid | ADCS |  | bool | HK_ADCS |  |  |  |  | true / false | False when blinded by Sun or Earth |
| GNSS_FIX | GNSS position fix | ADCS |  | bool | HK_ADCS |  |  |  |  | true / false |  |
| GNSS_LAT | Sub-satellite latitude | ADCS | deg | float | HK_ADCS |  |  |  |  | -90 to 90 |  |
| GNSS_LON | Sub-satellite longitude | ADCS | deg | float | HK_ADCS |  |  |  |  | -180 to 180 |  |
| GNSS_ALT | Altitude | ADCS | km | float | HK_ADCS | 530 |  | 520 |  | 0 to 1000 | Tracks orbit decay |
| OBC_MODE | Spacecraft mode | CDHS |  | enum | HK_CDHS |  |  |  |  | DETUMBLE, SAFE, NOMINAL, IMAGING, DOWNLINK | Mode diagram in the ConOps |
| OBC_UPTIME | Time since last boot | CDHS | s | uint32 | HK_CDHS |  |  |  |  | 0 to 4294967295 |  |
| OBC_OBT | Onboard time (CUC, seconds since mission epoch) | CDHS | s | uint32 | HK_CDHS |  |  |  |  | 0 to 4294967295 | Also sent in TM[9,2]; ground correlates it with UTC |
| OBC_TIME_SRC | Onboard time source | CDHS |  | enum | HK_CDHS |  |  |  |  | GNSS, FREE_RUNNING | FREE_RUNNING when GNSS time is lost; the clock drifts |
| OBC_REBOOT_CNT | Reboot counter | CDHS |  | uint16 | HK_CDHS |  |  |  |  | 0 to 65535 | Any increase triggers an event |
| OBC_RESET_CAUSE | Cause of the last reboot | CDHS |  | enum | HK_CDHS |  |  |  |  | POWER_ON, WATCHDOG, BROWNOUT, COMMANDED, EXCEPTION | Latched until the next reboot; reported with EV_OBC_REBOOT |
| OBC_TEMP | Onboard computer temperature | CDHS | °C | float | HK_CDHS | -10 | 50 | -20 | 60 | -40 to 85 |  |
| OBC_MEM_USED | Mass memory used | CDHS | % | float | HK_CDHS |  | 80 |  | 95 | 0 to 100 | Images waiting for downlink |
| OBC_SCHED_COUNT | Time-tagged commands queued | CDHS |  | uint16 | HK_CDHS |  |  |  |  | 0 to 500 | PUS service 11 |
| OBC_TC_ACC_CNT | Telecommands accepted | CDHS |  | uint16 | HK_CDHS |  |  |  |  | 0 to 65535 |  |
| OBC_TC_REJ_CNT | Telecommands rejected | CDHS |  | uint16 | HK_CDHS |  |  |  |  | 0 to 65535 | Any increase needs a check |
| OBC_STORE_HK_FILL | Housekeeping packet store fill level | CDHS | % | float | HK_CDHS |  | 90 |  | 95 | 0 to 100 | Stored housekeeping waiting for TC_STORE_DUMP |
| OBC_STORE_HK_STATUS | Housekeeping store: recording on or off | CDHS |  | enum | HK_CDHS |  |  |  |  | DISABLED, ENABLED | Also in TM[15,19] on request (TC_STORE_STATUS) |
| OBC_STORE_HK_DUMP | Housekeeping store: time-range dump in progress | CDHS |  | enum | HK_CDHS |  |  |  |  | IDLE, IN_PROGRESS | Started by TC_STORE_DUMP |
| OBC_STORE_EVT_FILL | Event packet store fill level | CDHS | % | float | HK_CDHS |  | 90 |  | 95 | 0 to 100 | Stored event reports waiting for TC_STORE_DUMP |
| OBC_STORE_EVT_STATUS | Event store: recording on or off | CDHS |  | enum | HK_CDHS |  |  |  |  | DISABLED, ENABLED | Also in TM[15,19] on request (TC_STORE_STATUS) |
| OBC_STORE_EVT_DUMP | Event store: time-range dump in progress | CDHS |  | enum | HK_CDHS |  |  |  |  | IDLE, IN_PROGRESS | Started by TC_STORE_DUMP |
| COM_UHF_RSSI | UHF received signal strength | COMMS | dBm | float | HK_COMMS | -110 |  | -120 |  | -140 to -40 | Only meaningful during a pass |
| COM_UHF_TEMP | UHF transceiver temperature | COMMS | °C | float | HK_COMMS | -10 | 50 | -20 | 60 | -40 to 85 |  |
| COM_SB_TX_ON | S-band transmitter on | COMMS |  | bool | HK_COMMS |  |  |  |  | true / false | On only during DOWNLINK |
| COM_SB_TEMP | S-band transmitter temperature | COMMS | °C | float | HK_COMMS |  | 50 |  | 60 | -40 to 85 | Heats up quickly when transmitting |
| COM_SB_BYTES_SENT | S-band bytes sent | COMMS | kB | uint32 | HK_COMMS |  |  |  |  | 0 to 4294967295 | During transfer of payload data |
| COM_SB_XFER_IMG | Image being downlinked over S-band | COMMS |  | uint32 | HK_COMMS |  |  |  |  | 0 to 4294967295 | 0 when idle; equals IMAGE_ID of TC_SBAND_DUMP |
| COM_SB_XFER_PCT | S-band transfer progress of the current image | COMMS | % | float | HK_COMMS |  |  |  |  | 0 to 100 | With COM_SB_BYTES_SENT, shows whether a dump will finish before LOS |
| COM_ANT_DEPLOYED | UHF antenna deployed | COMMS |  | bool | HK_COMMS |  |  |  |  | true / false | From the deployment switch; autonomous deployment 30 min after separation |
| PL_CAM_ON | Camera powered | PAYLOAD |  | bool | HK_PAYLOAD |  |  |  |  | true / false | On only during IMAGING |
| PL_DET_TEMP | Camera detector temperature | PAYLOAD | °C | float | HK_PAYLOAD |  | 30 |  | 35 | -30 to 60 | Image quality drops when hot |
| PL_IMG_COUNT | Images stored on board | PAYLOAD |  | uint16 | HK_PAYLOAD |  |  |  |  | 0 to 100 |  |
| PL_LAST_IMG_ID | Identifier of the last image captured | PAYLOAD |  | uint32 | HK_PAYLOAD |  |  |  |  | 0 to 4294967295 |  |
| TH_PANEL_T | Solar panel temperature | THERMAL | °C | float | HK_THERMAL | -40 | 80 | -50 | 90 | -60 to 120 | Swings between sunlight and eclipse |
| TH_HEATER_ON | Battery heater on | THERMAL |  | bool | HK_THERMAL |  |  |  |  | true / false | Mostly in eclipse |

## Telecommands

| Mnemonic | Description | PUS service | Arguments | Verification | Allowed in modes | Criticality | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TC_PING | Connection test | 17,1 | none | TM(17,2) reply, PUS 1 acceptance and completion | All | Low | First command of every pass |
| TC_SET_MODE | Change spacecraft mode | 8,1 | MODE: NOMINAL, IMAGING, DOWNLINK, SAFE | Completion when OBC_MODE equals MODE | All | High | SAFE to NOMINAL only by ground, after a health check |
| TC_UNIT_POWER | Switch a unit on or off | 8,1 | UNIT; STATE: ON, OFF | Completion when the unit's bit in EPS_SW_STATES matches | NOMINAL, IMAGING, DOWNLINK | Medium | Blocked for camera and S-band below 80% charge |
| TC_ADCS_SET_MODE | Change attitude mode | 8,1 | ADCS_MODE: SUN_POINT, NADIR | Completion when ADCS_MODE matches and ADCS_ATT_ERR below 2 deg | NOMINAL, IMAGING | Medium |  |
| TC_RW_DUMP | Momentum dump with magnetorquers | 8,1 | DURATION_S | Completion when all wheel speeds are below 2000 rpm | NOMINAL | Low |  |
| TC_CAPTURE_IMAGE | Capture one image strip | 8,1 | IMAGE_ID; DURATION_S | Completion when PL_LAST_IMG_ID equals IMAGE_ID | IMAGING | Medium | Normally sent time-tagged, out of contact |
| TC_SBAND_DUMP | Downlink an image over S-band | 8,1 | IMAGE_ID | Progress reports per block (COM_SB_XFER_PCT), completion at end of transfer | DOWNLINK | Medium | Needs a pass above 30 deg elevation |
| TC_DELETE_IMAGE | Delete an image from mass memory | 8,1 | IMAGE_ID | Completion when PL_IMG_COUNT drops by one | NOMINAL | Critical | Irreversible: only after ground confirms receipt |
| TC_HK_ENABLE | Enable a housekeeping packet | 3,5 | SID | Acceptance and completion | All | Low |  |
| TC_HK_DISABLE | Disable a housekeeping packet | 3,6 | SID | Acceptance and completion | All | Medium |  |
| TC_HK_RATE | Change a housekeeping packet's rate | 3,31 | SID; INTERVAL_S | Acceptance and completion | All | Low |  |
| TC_STORE_ENABLE | Enable storage | 15,1 | N; STORE_ID x N | Store status in TM[15,19] shows enabled | All | Medium |  |
| TC_STORE_DISABLE | Disable storage | 15,2 | N; STORE_ID x N | Store status shows disabled | All | Medium |  |
| TC_STORE_DUMP | Start Retrieval of Stored packets by time | 15,9 | STORE_ID; FROM_TIME; TO_TIME(UTC) | Stored packets arrive on GS; PUS 1 completion | All | Medium |  |
| TC_STORE_DELETE | Delete storage packets | 15,11 | STORAGE_TIME; N; STORE_ID x N | Store fill level drops | All | Medium |  |
| TC_STORE_STATUS | Request status of storage | 15,18 | none | TM[15,19] received | All | Low |  |
| TC_SCHED_INSERT | Insert time-tagged commands | 11,4 | RELEASE_TIME (UTC); embedded TC | Completion when OBC_SCHED_COUNT increases | All | Medium | Used for imaging out of contact |
| TC_SCHED_ENABLE | Enable the onboard schedule | 11,1 | none | Acceptance and completion | All | Medium |  |
| TC_SCHED_DISABLE | Disable the onboard schedule | 11,2 | none | Acceptance and completion | All | Medium | Stops all time-tagged commands |
| TC_SCHED_RESET | Delete all scheduled commands | 11,3 | none | Completion when OBC_SCHED_COUNT is 0 | All | High |  |
| TC_MON_ENABLE | Enable an onboard limit check | 12,1 | PARAMETER | Acceptance and completion | All | Medium | FDIR detection |
| TC_MON_DISABLE | Disable an onboard limit check | 12,2 | PARAMETER | Acceptance and completion | All | High | Some checks stay off in LEOP until calibrated |
| TC_MON_SET_LIMIT | Change a limit check's thresholds | 12,7 | PARAMETER; LOW; HIGH | Acceptance and completion | All | High |  |
| TC_EVENT_ENABLE | Enable an event report | 5,5 | EVENT | Acceptance and completion | All | Low |  |
| TC_EVENT_DISABLE | Disable an event report | 5,6 | EVENT | Acceptance and completion | All | Medium |  |
| TC_EVENT_ACTION_ENABLE | Enable an onboard event-action | 19,4 | EVENT | Acceptance and completion | All | High | FDIR recovery |
| TC_EVENT_ACTION_DISABLE | Disable an onboard event-action | 19,5 | EVENT | Acceptance and completion | All | Critical | Removes onboard protection |
| TC_SET_PARAM | Set an onboard parameter (for example heater set point) | 20,3 | PARAMETER; VALUE | Acceptance and completion | All | Medium |  |
| TC_OBC_RESET | Reboot the onboard computer | 8,1 | none | OBC_REBOOT_CNT increases; spacecraft in SAFE after reboot | SAFE | Critical | Last resort in contingencies |
| TC_TIME_RATE | Set the time report rate | 9,1 | RATE_EXP (one TM[9,2] every 2^RATE_EXP packets) | Acceptance and completion; TM[9,2] arrives at the new rate | All | Low | Time reports let ground correlate onboard time with UTC |
| TC_ANT_DEPLOY | Fire the UHF antenna deployment again | 8,1 | none | Completion when COM_ANT_DEPLOYED is true | DETUMBLE, SAFE | High | Only if autonomous deployment failed (LEOP) |

## Events

| Event | Severity | Trigger | Onboard action (PUS 19) | Operator response |
| --- | --- | --- | --- | --- |
| EV_SAFE_ENTRY | High | State of charge below 70%, or any other FDIR trigger | Payload and S-band off, ADCS to SUN_POINT, OBC_MODE to SAFE | Dump event log, diagnose, follow the contingency procedure |
| EV_PAYLOAD_OFF | Medium | State of charge below 80% | Camera and S-band off, imaging blocked | Check power trend; replan imaging |
| EV_BATT_COLD | Medium | Battery temperature below 0 °C | Heater on, charging inhibited | Check heater and thermal trend |
| EV_SBAND_HOT | Medium | S-band temperature above 60 °C | S-band transmitter off | Shorten later downlinks |
| EV_ATT_ERROR | High | Attitude error above 5 deg for 60 s in NADIR | Imaging aborted, ADCS to SUN_POINT | Check star tracker and wheels |
| EV_ST_BLIND | Info | Star tracker solution invalid | Gyro propagation | None if short; check if repeated |
| EV_RW_SATURATION | Medium | Any wheel above 5800 rpm | Automatic momentum dump | Check dump frequency in trends |
| EV_LCL_TRIP | High | Current limiter trips | Affected unit switched off | Diagnose before switching the unit back on |
| EV_OBC_REBOOT | High | Onboard computer reboot (report carries OBC_RESET_CAUSE) | Boot into SAFE | Dump event log; act on OBC_RESET_CAUSE |
| EV_MEM_FULL | Medium | Mass memory above 95% | Imaging blocked | Plan downlinks, delete confirmed images |
| EV_IMG_CAPTURED | Info | Image capture finished | None | Plan downlink |
| EV_SCHED_EXEC | Info | Time-tagged command executed | None | Check against the uploaded schedule |
| EV_TC_REJECTED | Low | Telecommand failed acceptance | None | Check the command and resend |
| EV_ANT_DEPLOYED | Info | UHF antenna deployment switch closed | None | Confirm in LEOP; first UHF contact can follow |
| EV_TIME_FREE_RUN | Low | GNSS time lost for more than 10 min | OBC_TIME_SRC to FREE_RUNNING | Check time correlation; time-tagged commands may drift |

## Packets

| Packet | PUS service | SID | APID | Rate [s] | Content |
| --- | --- | --- | --- | --- | --- |
| HK_EPS | 3,25 | 1 | 100 | 10 | Battery, solar array, consumption, switches |
| HK_ADCS | 3,25 | 2 | 101 | 10 | Attitude, rates, wheels, magnetometer, star tracker, GNSS |
| HK_CDHS | 3,25 | 3 | 102 | 30 | Mode, uptime, onboard time and source, reboots and cause, counters, memory, schedule, packet stores |
| HK_COMMS | 3,25 | 4 | 103 | 30 | UHF and S-band status and temperatures, antenna deployment, S-band transfer progress |
| HK_PAYLOAD | 3,25 | 5 | 104 | 30 | Camera status and image counters |
| HK_THERMAL | 3,25 | 6 | 105 | 60 | Panel temperature and heater state |
| EVENTS | 5,1 to 5,4 |  | 110 |  | Event reports, sent when they occur (severity = subtype) |
| TC_VERIFICATION | 1,1 to 1,8 |  | 111 |  | Acceptance, start, progress and completion reports for each command |
| STORE_STATUS | 15,19 |  | 112 |  | Packet store status report, sent on request (TC_STORE_STATUS); dumped packets keep their original APID and timestamp |
| TIME_REPORT | 9,2 |  | 113 |  | CUC time report every 2^n packets (set by TC_TIME_RATE); used for time correlation on ground |
