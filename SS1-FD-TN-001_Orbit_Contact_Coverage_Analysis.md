# SS1-FD-TN-001 — Orbit, Contact and Coverage Analysis

Dec 8, 2026 · @Andrea

SpaceSicily-1 technical note, Issue 1.0 (draft for review).

## 1. Summary

The baseline orbit meets the mission needs: 90% of Sicily is imaged in about 6 months with clear skies, and in 10 to 18 months for typical cloud cover. A mission life of at least 2 to 3 years gives a comfortable margin on the success criterion.

| Topic                      | Result                                                                                                                              |
|----------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| Orbit                      | Sun-synchronous, 550 km, inclination 97.59°, period 95.65 min, descending node verified at 10:30 local solar time                   |
| Ground station contacts    | 3.3 passes per day, 6.2 min on average, about 20 min of contact per day; 1.5 passes per day above 30° elevation                     |
| Eclipses                   | 34.3 min per orbit, 64% of each orbit in sunlight                                                                                   |
| Imaging passes over Sicily | In groups of 2 to 4 consecutive days, about every 20 days; 120 passes in 2 years, of which about 25 add more than 0.5% new coverage |
| 90% coverage, no clouds    | 173 days                                                                                                                            |
| 90% coverage, with clouds  | Median 301 / 458 / 551 days for 30 / 40 / 50% of passes cloudy                                                                      |

## 2. Scope, inputs and tools

This note verifies the baseline orbit from the SpaceSicily-1 ConOps and quantifies ground station contacts, eclipses and imaging coverage of Sicily. Its results feed the ConOps revisit section, the power budget and pass planning.

**Inputs (from the ConOps):**

| Parameter         | Value                                                                                                   |
|-------------------|---------------------------------------------------------------------------------------------------------|
| Orbit             | Sun-synchronous, 550 km altitude, near-circular (e = 0.0001), descending node at 10:30 local solar time |
| Epoch             | 1 January 2027, 00:00 UTC (arbitrary)                                                                   |
| Ground station    | Sicily, 37.2251°N 14.1679°E, 350 m altitude, minimum elevation 10°                                      |
| Imaging           | Nadir only, 20 km swath, descending (daylight) passes only                                              |
| Target area       | Sicily main island, 36-vertex coastline polygon (25,866 km²)                                            |
| Success criterion | At least 90% of Sicily imaged before end of life                                                        |

**Tools:** Python with sgp4 (orbit propagation, SGP4 model), skyfield (time scales, geometry, pass events, sunlight), numpy and matplotlib. The JPL DE421 ephemeris provides the Sun position for eclipse computation.

## 3. Orbit design and verification

The orbit is derived from the ConOps requirements, and the propagated result reproduces the 10:30 descending node exactly.

**Design steps:**

1.  **Inclination.** Earth's oblateness (J2) makes the orbit plane rotate. The inclination is solved so that this rotation equals 360° per year, which keeps the plane fixed relative to the Sun.

2.  **Right ascension of the ascending node (RAAN).** A 10:30 descending node means a 22:30 ascending node. The RAAN is set 157.5° (10.5 h × 15°/h) east of the mean Sun at epoch.

3.  **Propagation.** The elements initialise an SGP4 propagator with a small drag term (B\* = 2×10⁻⁵).

| Quantity                         | Value                            |
|----------------------------------|----------------------------------|
| Semi-major axis                  | 6,928.1 km                       |
| Inclination                      | 97.593°                          |
| RAAN at epoch                    | 77.922°                          |
| Period                           | 95.65 min (15.05 orbits per day) |
| Maximum latitude of ground track | 82.4° (180° − inclination)       |

**Verification:** the first descending equator crossing after epoch occurs at 00:23:50 UTC at 151.57°E, which is 10:30 local mean solar time, matching the requirement. The ground track turns at ±82.4°, as the inclination predicts.

## 4. Ground station contacts

The Sicily station sees the satellite about 3.3 times a day, for about 20 minutes of contact in total. Results cover 120 days from epoch, above 10° elevation.

| Quantity                           | Value                         |
|------------------------------------|-------------------------------|
| Passes                             | 397 in 120 days (3.3 per day) |
| Average pass duration              | 6.2 min (maximum about 8 min) |
| Contact time                       | About 20 min per day          |
| Passes above 30° maximum elevation | 1.5 per day                   |

**Daily pattern:** one high pass around 10:30–10:45 local time (up to about 70°), then two lower passes between 21:00 and 23:00. A short, low pass around midday occurs on some days.

**Implications:**

- The morning pass follows the imaging window closely, so it suits health checks and schedule uploads.

- At 1–2 Mbit/s on S-band, a compressed image strip of about 100 MB downlinks in one or two of the passes above 30°.

- The full pass list is exported to passes.csv for pass planning and for the operations simulator.

## 5. Eclipses

Each orbit has a 34.3-minute eclipse, so the satellite is in sunlight 64% of the time, slightly better than the 62% assumed in the ConOps power estimate.

| Quantity         | Value (1 January 2027)              |
|------------------|-------------------------------------|
| Eclipses per day | 15                                  |
| Eclipse duration | 34.3 min, constant through the day  |
| Sunlit fraction  | 64.1% per orbit, 64.2% over the day |

**Method:** one day sampled every 10 s; at each sample the Sun's position (DE421) shows whether Earth blocks it. Transitions into and out of shadow give each eclipse; partial eclipses at the start and end of the day are excluded.

**Checks:**

- Eclipse start times are spaced by the orbital period (95 min 40–50 s, within the 10 s sampling step).

- The theoretical maximum eclipse at 550 km is about 35.4 min, when the Sun lies in the orbit plane. The 10:30 node keeps the Sun about 20–25° off the plane (beta angle), which shortens it to about 34.5 min, consistent with the computed value.

**Implication for power:** scaling the 170 Wh/day generation estimate by 64/62 gives about 176 Wh/day. The power budget keeps 170 Wh/day, treating the difference as additional margin.

## 6. Coverage method

Coverage is computed on a grid: Sicily is divided into 2 km cells, and each cell is either imaged or not.

*[Figure: coverage processing chain · 6 steps (see the PDF version)]*

coverage processing chain · 6 steps

The chain separates the expensive orbit work (steps 1–5) from the cheap analysis (step 6), so cloud cases can be compared quickly.

**Key choices:**

- **Daylight only.** With a 10:30 descending node, descending passes are in daylight and ascending passes at night, so only descending passes are imaged.

- **Detection box.** At 60 s steps the satellite moves about 420 km along track. The detection box (11.8–16.3°E, 35.1–39.8°N) is taller than that distance, so no pass can fall between two samples.

- **Refinement.** Each detected pass is resampled at 1 s (about 7 km between points). Points are kept within the island box plus half a strip (12.25–15.85°E, 36.5–38.4°N), so tracks just offshore still count.

- **Strip test.** A grid cell is imaged when it lies within 10 km of a track point, using flat local coordinates centred on 14°E, 37.5°N.

- **Coverage.** Imaged cells divided by all land cells; overlapping strips count once.

*[Figure: orbit_ground_tracks-ts60.png (see the PDF version)]*

*Figure 1 — Ground track over two years, 50 orbits shown, evenly spaced (one every 14.4 days). Red: ascending passes (night); green: descending passes (daylight), the only ones used for imaging. Tracks turn at ±82.4° latitude (180° − inclination). The blue box marks the Sicily area (12.25–15.85°E, 36.5–38.4°N). The inset zooms on it and shows the refined 1 s tracks of all 120 descending passes over the island in two years: they run in parallel bands, tilted about 12° from north, which become the imaging strips of section 7.*

## 7. Coverage without clouds

With clear skies, 90% of Sicily is imaged on 23 June 2027, day 173 after epoch. After that, coverage creeps up slowly and reaches 99.9% only after about 21 months.

*[Figure: simulation output, 120 descending passes, 1 Jan 2027 to 17 Dec 2028 (see the PDF version)]*

simulation output, 120 descending passes, 1 Jan 2027 to 17 Dec 2028

**What drives the shape:**

- **Passes come in groups.** Each day the ground track shifts about 1.1° east, so a track crosses the island on 2–4 consecutive days, then no descending track crosses it for about 18 days. The curve rises in steps about 20 days apart.

- **The track pattern nearly repeats.** Later groups land close to strips already imaged, leaving thin unimaged slivers between strips. These fill only as the pattern slowly drifts, which explains the long plateau from October 2027 to May 2028.

- **Most passes add little.** Of 120 passes in two years, only about 25 add more than 0.5% of new ground; many add nothing. This is the basis of the acquisition-planning recommendation in section 10.

*[Figure: coverage-ts60.png (see the PDF version)]*

*Figure 2 — Coverage at the end of the two-year run, no clouds: 99.9% of the 6,470 land cells imaged (orange) after 120 descending passes. Green points are the refined 1 s track samples of every pass inside the keep box; each strip extends 10 km either side of them. Tracks just offshore still image coastal cells, which is why the keep box extends beyond the coastline.*

## 8. Cloud sensitivity (Monte Carlo)

Clouds slow coverage far more than the share of lost passes suggests: with 40% of passes cloudy, 90% coverage takes 2.6 times longer than with clear skies.

**Method:** each pass is independently cloudy with a fixed probability; a cloudy pass contributes no coverage. For each probability, 100 runs with a fixed random seed give the distribution of the day on which 90% coverage is first reached. The pass list and strips are computed once and cached, so each case runs in seconds.

| Cloudy passes | Median days to 90% | 90% of runs within | Best / worst run | Runs reaching 90% in 720 days |
|---------------|--------------------|--------------------|------------------|-------------------------------|
| 0%            | 173                | 173                | 173 / 173        | 100/100                       |
| 30%           | 301 (≈10 months)   | 469 (≈15.5 months) | 173 / 634        | 100/100                       |
| 40%           | 458 (≈15 months)   | 592 (≈19.5 months) | 173 / 654        | 100/100                       |
| 50%           | 551 (≈18 months)   | 662 (≈22 months)\* | 257 / 714        | 99/100                        |

\*Computed from the 99 runs that reached 90%; the true value is slightly higher.

**Interpretation:**

- **The typical case is very sensitive to clouds.** A strip missed to cloud can only be imaged again when the track pattern returns over it, often months later. Each lost pass costs a cycle of the pattern, not one revisit interval.

- **The worst case is set by orbit geometry.** It barely improves from 50% to 30% cloud (714 to 634 days): the last strips are crossed by few track groups, months apart, whatever the weather.

- **At 50% cloudy passes, two years is no longer always enough** (1 run in 100 misses 90%).

## 9. Limitations and assumptions

The 6-month and 10–18-month figures are robust; the dates for the last few percent of coverage are not.

| Area           | Assumption                                                                               | Effect on results                                                                                                                                         |
|----------------|------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Orbit model    | SGP4 with a fixed drag term; Kepler mean motion used where SGP4 expects Kozai convention | Real drag depends on solar activity and shifts the track pattern over months. Dates beyond about 6 months are indicative only.                            |
| Swath          | 20 km, nadir only, no pointing errors                                                    | Real swath edges and attitude errors would widen gaps slightly.                                                                                           |
| Coastline      | 36-vertex polygon, accurate to about 1–2% in area; minor islands excluded                | Edge cells may be counted wrongly; negligible against a 20 km strip.                                                                                      |
| Grid           | 2 km cells                                                                               | Each strip edge is off by at most one cell; a 1 km run would confirm grid independence.                                                                   |
| Clouds         | Each pass independent, one probability for the whole year                                | Ignores seasons (clearer summers) and consecutive cloudy days. A monthly model would make results depend on start date.                                   |
| Ground segment | Station always available; no conflicts between imaging, downlink and power               | Real power and downlink limits may forbid imaging on some passes.                                                                                         |
| Pass detection | 60 s samples with an enlarged detection box, refined at 1 s per pass                     | Detection box sized analytically so no pass can fall between samples. No cross-check against a finer time step was run (accepted to save computing time). |

## 10. Conclusions and recommendations

The baseline orbit and single Sicily station support the mission objective; the main operational lever is acquisition planning.

**Conclusions:**

1.  The orbit design is verified: sun-synchronous at 97.593°, descending node at 10:30.

2.  The station gives about 20 minutes of contact per day, enough for housekeeping, schedule uploads and image downlink.

3.  The 64% sunlit fraction confirms the ConOps power assumption, with a small margin.

4.  Imaging passes come in groups of 2–4 days about every 20 days, not evenly once a week.

5.  90% coverage takes about 6 months with clear skies and 10–18 months for 30–50% cloudy passes. The success criterion is met within two years in all but the cloudiest case.

**Recommendations:**

- **Mission life of at least 2–3 years.** It covers the worst cloud cases with margin.

- **Acquisition planning.** Only about 25 of 120 passes in two years add more than 0.5% new coverage. Image only passes that add new ground, and use weather forecasts to skip cloudy ones; this saves power, memory and downlink.

- **Seasonal cloud model.** Replace the fixed probability with monthly values to assess the effect of launch date.

**Open actions:**

- [ ] Grid independence: repeat coverage on a 1 km grid.

- [ ] Add the seasonal cloud model and repeat the Monte Carlo.

- [ ] Feed eclipse timing and pass windows into the power budget and the operations simulator.
