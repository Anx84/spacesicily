# SpaceSicily-1 — Concept of Operations (ConOps)

Nov 8, 2026 · @Andrea

## Mission objectives

SpaceSicily-1 is a 3U CubeSat that takes high-resolution images of Sicily on sunlit passes and downlinks them to a ground station in Sicily.

- **Primary:** image a strip of Sicily whenever the nadir ground track crosses the island in daylight, and build a mosaic of the island over the mission life.

- **Secondary:** run end-to-end operations from Sicily: telemetry and telecommand, time-tagged imaging, image downlink and ground processing.

**Success criteria:**

- Minimum: at least one image of Sicily acquired, downlinked and geolocated.

- Full: at least 90% of Sicily covered by the mosaic before end of life.

The original goal of an image every day does not fit a nadir-only design. Section 2 explains why and what the realistic cadence is.

## Key design decisions

The four baseline choices favour simplicity and robustness over imaging cadence. The main cost is revisit: with nadir-only pointing, Sicily gets imaged roughly once a week, not daily.

| Decision     | Choice                                                                 | Operational consequence                                                                                                                                                                  |
|--------------|------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Orbit        | Sun-synchronous, 550 km, descending crossing at 10:30 local solar time | Same lighting on every pass; morning crossings usually see fewer clouds. Contacts with the Sicily station cluster in a morning and an evening window.                                    |
| Camera       | High resolution (5 m per pixel), partial coverage                      | Each image is a narrow strip, typically tens of km wide. The island is covered piece by piece.                                                                                           |
| Pointing     | Nadir only                                                             | Simplest attitude profile and fewest commands. The ground track alone decides which strip gets imaged.                                                                                   |
| Solar panels | Body-mounted                                                           | No deployment mechanisms, so fewer single points of failure. Less power, roughly 5 to 8 W orbit average for a 3U (approximate). Camera and S-band transmitter run only in short windows. |

### Consequence: revisit with nadir-only pointing

At 37.5°N, successive ground tracks are about 2,100 km apart (Earth turns about 24° per 95-minute orbit). Sicily is about 280 km wide east to west, and a strip adds a few tens of km. So only about 1 sunlit pass in 7 crosses the island: **roughly one image per week**, each on a different strip. These are back-of-envelope figures, to be checked with a pass prediction in Python (skyfield).

Simulation (Python, 2 km grid, 20 km strip, no clouds) confirms it and refines it: passes come in groups of 2 to 3 consecutive days, about 21 days apart. 90% of Sicily is covered on 23 June 2027 when starting on 1 January: about 6 months. Over two years, coverage then plateaus around 93 to 97% and reaches 99.9% only after about 21 months, because later tracks mostly repeat strips already imaged. Of 120 passes in two years, only about 25 add more than 0.5% of new ground. With clouds (Monte Carlo, 100 runs per case), 90% coverage takes a median of 301, 458 and 551 days for 30, 40 and 50% of passes cloudy (about 10, 15 and 18 months); 90% of runs finish within 469, 592 and 662 days. At 50% cloudy passes, 1 run in 100 does not reach 90% within two years. Mission life should therefore be at least 2 to 3 years. Details in SS1-FD-TN-001. This cadence still supports the mosaic objective. If daily imaging becomes a hard requirement, off-nadir pointing has to come back into the design.

### How body-mounted panels shape operations

With panels fixed to the body, the satellite cannot face the Sun while it looks down at Sicily. Proposed solution: fly sun-pointing by default to charge, and slew to nadir only for imaging. That gives the two attitude modes in section 4.

## Spacecraft overview

SpaceSicily-1 has seven subsystems and no propulsion, so its attitude system is an ADCS, not an AOCS.

| Subsystem                | Equipment                                                                                                 | What operations watches                                                                                         |
|--------------------------|-----------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------|
| Power (EPS)              | Body-mounted solar cells, Li-ion battery, power distribution board with MPPT and current limiters         | Battery voltage and state of charge, solar current per face, unit on/off switch states, current-limiter trips   |
| ADCS                     | Magnetometer, magnetorquers, 3 reaction wheels, gyro/IMU, coarse sun sensors, star tracker, GNSS receiver | Attitude error, wheel speeds and momentum dumps, star tracker validity (Sun/Earth blinding), GNSS lock and time |
| Onboard computer (CDHS)  | Flight computer, mass memory for images, time-tagged command schedule                                     | Mode, reboot counter, schedule contents, memory fill level, event log                                           |
| Communications           | UHF transceiver + deployable antenna (TT&C, beacon); S-band transmitter + patch antenna (image downlink)  | Link quality, transmitter temperature, received command counter                                                 |
| Payload                  | High-resolution camera                                                                                    | Power state, detector temperature, images captured and stored                                                   |
| Thermal                  | Coatings and tapes, battery heaters, thermistors                                                          | Temperatures everywhere; battery must stay above 0 °C to charge                                                 |
| Structure and mechanisms | 3U frame, UHF antenna release, kill switches and Remove-Before-Flight pin                                 | Antenna deployed flag; deployment happens once, in LEOP                                                         |

## Spacecraft modes

SpaceSicily-1 has five modes plus the separation event. The satellite can fall into SAFE on its own, but only the ground can bring it out.

*[Figure: spacecraft modes · 6 states, FDIR to SAFE (see the PDF version)]*

spacecraft modes · 6 states, FDIR to SAFE

NOMINAL is the home mode: sun-pointing so the body-mounted panels charge. IMAGING and DOWNLINK are short excursions from it.

| Transition            | Trigger                                                                                                                                                                         | Decided by                          |
|-----------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------|
| Separation → DETUMBLE | Ejection from the dispenser releases the kill switches                                                                                                                          | Onboard                             |
| DETUMBLE → SAFE       | Rotation rates below a threshold                                                                                                                                                | Onboard                             |
| SAFE → NOMINAL        | Operator command after checking health                                                                                                                                          | Ground only                         |
| NOMINAL → IMAGING     | Time-tagged schedule entry                                                                                                                                                      | Planned by ground, executed onboard |
| IMAGING → NOMINAL     | Capture complete                                                                                                                                                                | Onboard                             |
| NOMINAL → DOWNLINK    | Pass start, from schedule or command                                                                                                                                            | Ground                              |
| DOWNLINK → NOMINAL    | Pass end                                                                                                                                                                        | Onboard                             |
| Any mode → SAFE       | FDIR: battery undervoltage, large attitude error, overtemperature, computer reset. Battery thresholds: payload off below 80% state of charge, SAFE below 70% (SS1 Power Budget) | Onboard                             |

## Ground segment

One ground station in Sicily (37.2251°N, 14.1679°E) handles both telecommand and image downlink. Yamcs is the mission control system: on a local PC first, later on the Proxmox server.

| Element          | Equipment                                                              | Purpose                                         |
|------------------|------------------------------------------------------------------------|-------------------------------------------------|
| UHF station      | Yagi antenna on an azimuth/elevation rotator, SDR, low-noise amplifier | Telemetry, telecommands, beacon reception       |
| S-band station   | Dish of about 1 to 3 m, SDR, low-noise amplifier                       | Image downlink                                  |
| Station computer | Rotator control, SDR software, packet forwarding                       | Tracks the satellite and feeds packets to Yamcs |
| Mission control  | Yamcs + displays + procedure scripts                                   | Monitoring, commanding, archive                 |

**Contacts (computed, 30 days from 1 Jan 2027, elevation above 10°):** about 3.4 passes per day, 6 minutes on average and at most about 8, so about 21 minutes of contact per day. One high pass around 10:30 local time, then two lower ones around 21:00 to 23:00. About 1.5 passes per day climb above 30°, the best ones for S-band downlink.

**Data flow for one image:**

1.  Ground plans which upcoming sunlit pass crosses Sicily.

2.  On a UHF pass, operators upload a time-tagged schedule: slew to nadir, camera on, capture, camera off, back to sun-pointing.

3.  The satellite executes it out of contact and stores the image in mass memory.

4.  On the following passes, the S-band transmitter downlinks the image.

5.  Ground processing geolocates the strip and adds it to the mosaic.

A real mission would also need ITU frequency coordination for both links. That is out of scope for the simulation.

## Mission phases

The mission runs through four phases. Operations are most intense at the start and become mostly automated in routine. Durations are still to be decided.

| Phase                         | What happens                                                                                               | Operations style                                                  |
|-------------------------------|------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------|
| LEOP (launch and early orbit) | Separation from the dispenser, UHF antenna deployment, detumbling, first beacon received in Sicily         | Every pass staffed; first contact is the key milestone            |
| Commissioning                 | Each subsystem checked in turn: EPS, ADCS calibration, star tracker, GNSS, S-band link, camera first light | Step-by-step commissioning procedures, one subsystem at a time    |
| Routine                       | Imaging when the track crosses Sicily, downlink on later passes, health monitoring and trending            | Schedule-driven; operator reviews telemetry and uploads schedules |
| End of life                   | Natural orbit decay; passivation (transmitters off, batteries disconnected) before re-entry                | Final procedures, then the mission ends                           |

## Operational scenarios

Three scenarios show how the modes, the station and the schedule work together. Each one later becomes procedures in the Flight Operations Plan.

### A routine day

- **Morning pass window:** download housekeeping, check health and alarms, upload the next schedule if an imaging opportunity is coming.

- **Out of contact:** the satellite sun-points and charges; any scheduled imaging runs on its own.

- **Evening pass window:** downlink stored images over S-band, review the event log, trend battery and temperatures.

### An imaging pass

1.  Flight dynamics predicts a sunlit pass whose ground track crosses Sicily.

2.  The operator checks the power forecast: battery state of charge must allow slew, camera and later downlink.

3.  The schedule is uploaded and verified on board (PUS service 11, time-tagged commands).

4.  At the scheduled time the satellite slews to nadir, captures, and returns to sun-pointing.

5.  Next contact: the operator confirms the capture in telemetry and plans the downlink.

### Safe mode during the night

1.  In eclipse, the battery voltage drops below its safe-mode threshold.

2.  Onboard FDIR switches off the payload and S-band, enters SAFE (coarse sun-pointing) and logs an event (PUS service 5).

3.  At the next pass, the operator sees SAFE on the overview display and dumps the event log.

4.  The operator diagnoses the cause and follows the matching contingency recovery procedure.

5.  Once the battery has recovered, a ground command returns the satellite to NOMINAL. The satellite never leaves SAFE on its own.

## Constraints and open questions

Power is the tightest constraint; revisit is the biggest open question.

**Constraints**

- **Power:** body-mounted cells limit how long the camera and S-band transmitter can run per orbit. Computed for 5 Jan 2027: 34.2 min of eclipse per orbit, 64% of each orbit in sunlight. Power budget: the worst orbit (DOWNLINK) uses 58% of the energy generated, within the 75% limit, and the battery stays above about 83% charge (SS1 Power Budget).

- **Thermal:** the Li-ion battery must not be charged below 0 °C, so heaters run in cold eclipses.

- **Downlink volume:** each pass of up to about 10 minutes limits how many images come down per day.

- **Pointing:** the star tracker must not look at the Sun; this constrains slews and attitude.

- **No propulsion:** no collision-avoidance manoeuvres; the orbit decays naturally.

**Open questions (decisions for Andrea)**

- [x] Accept roughly weekly revisit, or reopen off-nadir pointing? Yes accept weekly revisits

- [x] Exact altitude and crossing time (for example 500 or 550 km, 10:30)? 550km 10.30 is ok

- [x] Target resolution and image size: these set mass memory and downlink time. 1px 5meters

- [x] Ground station location in Sicily (coordinates), needed for pass predictions. 37°13'30.2"N 14°10'04.5"E

- [x] Numbers for the success criteria. Manage to cover at least 90% of sicily before EOL

- [x] Power budget per mode: generation vs consumption over one orbit. Generation: 170 Wh per day (about 11 Wh per orbit) - Consumption should stay at least 25% below that

- [x] Safe-mode thresholds (battery voltage, attitude error, temperatures). Battery: payload off below 80% state of charge, SAFE below 70%, return to NOMINAL allowed from 90% by ground command (SS1 Power Budget). Attitude error and temperature thresholds still to be defined.
