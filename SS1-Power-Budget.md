# SS1 Power Budget

SpaceSicily-1 power budget, Issue 1.0 (draft), 8 December 2026. Live version: the "SS1 Power Budget" sheet; spreadsheet copy: `SS1-Power-Budget.xlsx`.

Every mode stays within the 75% margin: the worst orbit (DOWNLINK) uses 58% of the energy generated, and the battery never drops below about 83% state of charge, even with no sunlight for a full orbit.

## Inputs

| Parameter | Value |
| --- | --- |
| Generation per day | 170 Wh |
| Orbits per day | 15.05 |
| Orbit period | 95.65 min |
| Eclipse per orbit | 34.3 min |
| Generation per orbit | 11.30 Wh |
| Max consumption, share of generation | 75% |
| Battery capacity | 38 Wh |
| Max depth of discharge per orbit | 20% |

## Units and on-time per orbit, by mode

Unit powers are typical CubeSat values, to verify against datasheets.

| Unit | Power when on [W] | NOMINAL [min/orbit] | IMAGING [min/orbit] | DOWNLINK [min/orbit] | SAFE [min/orbit] | Note |
| --- | --- | --- | --- | --- | --- | --- |
| Onboard computer | 0.4 | 95.7 | 95.7 | 95.7 | 95.7 | Always on |
| EPS board (own use) | 0.2 | 95.7 | 95.7 | 95.7 | 95.7 | Always on |
| UHF receiver | 0.2 | 95.7 | 95.7 | 95.7 | 95.7 | Always listening for commands |
| UHF transmitter | 2.5 | 0 | 0 | 6 | 1 | Telemetry during one pass; beacon in SAFE |
| ADCS computer and sensors | 0.5 | 95.7 | 95.7 | 95.7 | 95.7 | Sun sensors, magnetometer, gyro |
| Reaction wheels (3) | 0.6 | 95.7 | 95.7 | 95.7 | 0 | Off in SAFE |
| Magnetorquers | 0.4 | 48 | 48 | 48 | 95.7 | Momentum dumps; full time in SAFE |
| Star tracker | 1.0 | 95.7 | 95.7 | 95.7 | 0 | Off in SAFE |
| GNSS receiver | 0.8 | 10 | 15 | 10 | 0 | Position and time fixes |
| Camera | 5.0 | 0 | 5 | 0 | 0 | Warm-up plus capture |
| S-band transmitter | 10.0 | 0 | 0 | 6 | 0 | One 6 min pass |
| Battery heater | 1.5 | 10 | 10 | 10 | 10 | Cold eclipses |

## Results per mode

| Result | NOMINAL | IMAGING | DOWNLINK | SAFE |
| --- | --- | --- | --- | --- |
| Energy per orbit [Wh] | 5.33 | 5.81 | 6.58 | 3.00 |
| Share of generation | 47% | 51% | 58% | 27% |
| Within 75% margin | Yes | Yes | Yes | Yes |
| Depth of discharge, eclipse share | 5.0% | 5.5% | 6.2% | 2.8% |
| Depth of discharge, no sunlight for a full orbit | 14.0% | 15.3% | 17.3% | 7.9% |

The full-orbit figure is a conservative bound. It also covers the evening downlink passes, which fall in eclipse.

## Proposed FDIR thresholds (battery state of charge)

| Threshold | State of charge | Action |
| --- | --- | --- |
| Payload off | 80% | Camera and S-band blocked until charge recovers |
| SAFE mode entry | 70% | Non-essential loads off, coarse sun-pointing |
| Return to NOMINAL allowed | 90% | Ground command only, after diagnosis |

In normal operations the battery stays above about 83%, so these thresholds only trip when something is wrong.
