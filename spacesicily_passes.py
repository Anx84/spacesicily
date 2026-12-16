"""
SpaceSicily-1 - flight dynamics starter (steps 1 and 2)

Step 1: build the orbit from the ConOps (550 km, sun-synchronous, 10:30 descending node)
        and check that it really has those properties.
Step 2: predict ground-station passes over the Sicily station for 30 days.

Steps 3 (eclipses) and 4 (Sicily coverage) are yours - see the TODOs at the bottom.

Install once:   pip install skyfield sgp4 tzdata
Run:            python spacesicily_passes.py
"""

import csv
import math
import time

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sgp4.api import Satrec, WGS72
from skyfield.api import EarthSatellite, load, wgs84
from pathlib import Path as FilePath
from matplotlib.path import Path

# ---------------------------------------------------------------------------
# Mission parameters (from the ConOps)
# ---------------------------------------------------------------------------
ALTITUDE_KM = 550.0          # orbit altitude
LTDN_HOURS = 10.5            # local time of descending node: 10:30
EPOCH = datetime(2027, 1, 1, 0, 0, 0, tzinfo=timezone.utc)   # arbitrary "launch" epoch
DAYS = 120                    # prediction window

STATION_NAME = "Sicily GS"
STATION_LAT = 37.225056      # 37°13'30.2"N
STATION_LON = 14.167917      # 14°10'04.5"E
STATION_ALT_M = 350.0        # station altitude above sea level [m]
MIN_ELEVATION_DEG = 10.0     # below ~10° the link is poor (terrain, long path through atmosphere)

LOCAL_TZ = ZoneInfo("Europe/Rome")

# ---------------------------------------------------------------------------
# Physical constants
# ---------------------------------------------------------------------------
MU = 398600.4418             # Earth's gravitational parameter [km^3/s^2]
RE = 6378.137                # Earth's equatorial radius [km]
J2 = 1.08262668e-3           # Earth's oblateness coefficient
YEAR_S = 365.2422 * 86400    # tropical year [s]

# ---------------------------------------------------------------------------
# SICILY PLOT DATA
# ---------------------------------------------------------------------------
DETECT_BBOX = (11.8, 16.3, 35.1, 39.8)   # catches every pass at 60 s steps
KEEP_BBOX   = (12.25, 15.85, 36.5, 38.4)  # box + half a strip, for refined points
COAST_FILE = FilePath(__file__).parent / "sicily_coast.csv"
PASS_GAP_S = 60 * 10                 # if >10 min between descending points, it's a new pass

CACHE_FILE = FilePath(__file__).parent / "coverage_cache.npz"
HALF_WIDTH_KM = 10.0       # half of the 20 km strip
CLOUD_PROB = 0.5           # chance that a pass is cloudy
N_RUNS = 100               # Monte Carlo runs
TARGET_PCT = 90.0          # success criterion


# ---------------------------------------------------------------------------
# STEP 1 - build the orbit
# ---------------------------------------------------------------------------
def sun_synchronous_inclination(a_km):
    """Inclination at which J2 makes the orbit plane turn 360° per year,
    i.e. it follows the Sun: that's what 'sun-synchronous' means."""
    n = math.sqrt(MU / a_km**3)                          # mean motion [rad/s]
    raan_rate_needed = 2 * math.pi / YEAR_S              # [rad/s]
    cos_i = -raan_rate_needed / (1.5 * n * J2 * (RE / a_km) ** 2)
    return math.degrees(math.acos(cos_i))


def mean_sun_right_ascension_deg(dt_utc):
    """Right ascension of the 'mean Sun' (low-precision formula, good to ~0.01°).
    Local mean solar time is measured relative to this."""
    jd = dt_utc.timestamp() / 86400.0 + 2440587.5
    n = jd - 2451545.0
    return (280.460 + 0.9856474 * n) % 360.0


def raan_for_ltdn(dt_utc, ltdn_hours):
    """The descending node at 10:30 means the ascending node is at 22:30.
    Each hour of local time away from noon = 15° away from the Sun's direction."""
    ltan = (ltdn_hours + 12.0) % 24.0
    return (mean_sun_right_ascension_deg(dt_utc) + (ltan - 12.0) * 15.0) % 360.0


def build_satellite(ts):
    a = RE + ALTITUDE_KM
    inc = sun_synchronous_inclination(a)
    raan = raan_for_ltdn(EPOCH, LTDN_HOURS)
    n_rad_per_min = math.sqrt(MU / a**3) * 60.0

    sat = Satrec()
    sat.sgp4init(
        WGS72, "i",
        99999,                                    # catalogue number (fictional)
        (EPOCH - datetime(1949, 12, 31, tzinfo=timezone.utc)).total_seconds() / 86400.0,
        2.0e-5,                                   # B* drag term - small; matters for decay, not for 30 days
        0.0, 0.0,                                 # ndot, nddot (unused by SGP4)
        0.0001,                                   # eccentricity - nearly circular
        math.radians(90.0),                       # argument of perigee
        math.radians(inc),                        # inclination
        0.0,                                      # mean anomaly - start at perigee
        n_rad_per_min,                            # mean motion [rad/min]
        math.radians(raan),                       # RAAN
    )
    period_min = 2 * math.pi / n_rad_per_min
    print("STEP 1 - orbit")
    print(f"  semi-major axis : {a:8.1f} km")
    print(f"  inclination     : {inc:8.3f} deg (sun-synchronous)")
    print(f"  RAAN at epoch   : {raan:8.3f} deg")
    print(f"  period          : {period_min:8.2f} min  ->  {1440 / period_min:.2f} orbits/day")
    return EarthSatellite.from_satrec(sat, ts), period_min


def check_descending_node(sat, ts, period_min):
    """Verify the design: find the first descending node (latitude goes + to -)
    and compute its local mean solar time. It should come out near 10:30."""
    steps = int(period_min * 60 / 10) + 10                       # 10 s steps over ~1 orbit
    times = ts.utc(EPOCH.year, EPOCH.month, EPOCH.day, 0, 0, range(0, steps * 10, 10))
    lat = wgs84.latlon_of(sat.at(times))[0].degrees
    for i in range(len(lat) - 1):
        if lat[i] > 0 >= lat[i + 1]:
            t = times[i]
            lon = wgs84.latlon_of(sat.at(t))[1].degrees
            utc = t.utc_datetime()
            solar_h = (utc.hour + utc.minute / 60 + utc.second / 3600 + lon / 15.0) % 24
            print(f"  descending node : {utc:%Y-%m-%d %H:%M:%S} UTC at lon {lon:7.2f} deg "
                  f"-> local solar time {int(solar_h):02d}:{int(solar_h % 1 * 60):02d}  (target 10:30)")
            return
    print("  descending node not found - check the orbit")


# ---------------------------------------------------------------------------
# STEP 2 - ground station passes
# ---------------------------------------------------------------------------
def predict_passes(sat, ts):
    station = wgs84.latlon(STATION_LAT, STATION_LON, elevation_m=STATION_ALT_M)
    t0 = ts.from_datetime(EPOCH)
    t1 = ts.from_datetime(EPOCH + timedelta(days=DAYS))
    times, events = sat.find_events(station, t0, t1, altitude_degrees=MIN_ELEVATION_DEG)

    passes, current = [], {}
    for t, ev in zip(times, events):          # ev: 0 = rise, 1 = culmination, 2 = set
        if ev == 0:
            current = {"aos": t}
        elif ev == 1 and "aos" in current:
            alt, _, _ = (sat - station).at(t).altaz()
            current["tca"], current["max_el"] = t, alt.degrees
        elif ev == 2 and "tca" in current:
            current["los"] = t
            current["duration_min"] = (t.utc_datetime() - current["aos"].utc_datetime()).total_seconds() / 60
            passes.append(current)
            current = {}
    return passes


def report_passes(passes):
    print(f"\nSTEP 2 - passes over {STATION_NAME} (elevation > {MIN_ELEVATION_DEG:.0f}°), {DAYS} days")
    print(f"  {'AOS (local)':<19} {'LOS (local)':<9} {'dur [min]':>9} {'max el [deg]':>12}")
    for p in passes[:12]:                                   # first few, as a sample
        aos = p["aos"].utc_datetime().astimezone(LOCAL_TZ)
        los = p["los"].utc_datetime().astimezone(LOCAL_TZ)
        print(f"  {aos:%Y-%m-%d %H:%M}   {los:%H:%M}   {p['duration_min']:9.1f} {p['max_el']:12.1f}")
    print(f"  ... ({len(passes)} passes in total)")

    if passes:
        per_day = len(passes) / DAYS
        avg_dur = sum(p["duration_min"] for p in passes) / len(passes)
        contact_per_day = per_day * avg_dur
        print(f"\n  passes per day        : {per_day:.1f}")
        print(f"  average pass duration : {avg_dur:.1f} min")
        print(f"  contact time per day  : {contact_per_day:.0f} min")
        good = [p for p in passes if p["max_el"] >= 30]
        print(f"  passes above 30° max  : {len(good) / DAYS:.1f} per day  (best for S-band downlink)")

    with open("passes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["aos_utc", "tca_utc", "los_utc", "duration_min", "max_elevation_deg"])
        for p in passes:
            w.writerow([p["aos"].utc_strftime("%Y-%m-%dT%H:%M:%SZ"),
                        p["tca"].utc_strftime("%Y-%m-%dT%H:%M:%SZ"),
                        p["los"].utc_strftime("%Y-%m-%dT%H:%M:%SZ"),
                        f"{p['duration_min']:.2f}", f"{p['max_el']:.1f}"])
    print("\n  full list written to passes.csv")

    # -----------------------------------------------------------------------
    # STEP 3  - eclipses
    #   Load an ephemeris:  eph = load('de421.bsp')   (downloads ~17 MB once)
    #   sat.at(t).is_sunlit(eph) tells you if the satellite is in sunlight.
    #   Sample one day every 10-30 s, find the sunlit -> shadow transitions,
    #   and report eclipse duration per orbit and the sunlit fraction.
    #   Check: does the sunlit fraction match the ~62% used in the power estimate?
    #
def report_eclipses(sat, ts, period_min, step_s=10):
    eph=load('de421.bsp')
    t=ts.utc(COVERAGE_START.year, COVERAGE_START.month, COVERAGE_START.day, 0, 0, range(0, 86400, step_s)) #1 day time vector
    sunlit=sat.at(t).is_sunlit(eph) # is my sat sunlit during times in vector
    change=np.diff(sunlit.astype(int)) # find the transitions from sunlit to shadow and vice versa
    enter=np.where(change==-1)[0]+1 # first sample in shadow
    leave=np.where(change==1)[0]+1 # first sample in sunlit
    if len(enter)==0:
        print("No eclipses found in the day")
        return
    leave=leave[leave>enter[0]] # only consider eclipses after the first enter
    n=min(len(enter),len(leave )) # day may end in shadow, so we drop the last one
    durations = (leave[:n]-enter[:n])*step_s/60 # eclipse durations in minutes

    print(f"\nSTEP 3 - eclipses on {COVERAGE_START.year}-{COVERAGE_START.month:02d}-{COVERAGE_START.day:02d}")
    print(f"  {'#':<4} {'start (UTC)':<12} {'dur. [min]':>10}")
    for k, (i, d) in enumerate(zip(enter[:n], durations), start=1):
        print(f"  {k:<4} {t[i].utc_strftime('%H:%M:%S'):<12} {d:10.1f}")

    print(f"\n  eclipses per day       : {n}")
    print(f"  average / max eclipse  : {durations.mean():.1f} / {durations.max():.1f} min")
    print(f"  sunlit fraction (day)  : {sunlit.mean() * 100:.1f} %")
    print(f"  sunlit fraction (orbit): {(1 - durations.mean() / period_min) * 100:.1f} %")


def ground_track(sat, ts, start, days, step_s=10):
    """Sub-satellite points over [start, start + days].
    Returns t (skyfield Time array), lat_deg, lon_deg, descending (bool array)."""
    t = ts.utc(start.year, start.month, start.day, 0, 0, range(0, days * 86400, step_s))
    lat, lon = wgs84.latlon_of(sat.at(t))
    lat_deg, lon_deg = lat.degrees, lon.degrees
    # heading south = latitude decreasing; first sample has no predecessor -> False
    descending = np.insert(np.diff(lat_deg) < 0, 0, False)
    return t, lat_deg, lon_deg, descending

def load_sicily(path=COAST_FILE):
    """Returns the coastline as an (N, 2) array [lat, lon] and a matplotlib Path
    in (lon, lat) order - the order Path and plots use - for inside/outside tests."""
    coast = np.loadtxt(path, dtype=float, delimiter=',', skiprows=2)
    coast_path = Path(np.column_stack([coast[:, 1], coast[:, 0]]))
    return coast, coast_path

def find_sicily_passes(t, lat, lon, descending, bbox=DETECT_BBOX, gap_s=PASS_GAP_S):
    """Descending points inside the bounding box, split into separate passes.
    Returns a list of dicts: {'t': Time array, 'lat': array, 'lon': array}."""
    lon_min, lon_max, lat_min, lat_max = bbox
    in_box = (lat >= lat_min) & (lat <= lat_max) & (lon >= lon_min) & (lon <= lon_max)
    idx = np.where(in_box & descending)[0]
    if len(idx) == 0:
        return []
    step_s = (t[1].utc_datetime() - t[0].utc_datetime()).total_seconds()
    breaks = np.where(np.diff(idx) * step_s > gap_s)[0] + 1   # where a new pass starts
    return [{"t": t[g], "lat": lat[g], "lon": lon[g]} for g in np.split(idx, breaks)]

def make_land_grid(coast_path, step_km=2.0):
    """
    Create a grid of points on land within the specified bounding box.
    """
    lat_range = np.arange(KEEP_BBOX[2], KEEP_BBOX[3], step_km / 110.57)
    lon_range = np.arange(KEEP_BBOX[0], KEEP_BBOX[1], step_km / 88.3)
    lon_grid, lat_grid = np.meshgrid(lon_range, lat_range)
    points = np.column_stack([lon_grid.ravel(), lat_grid.ravel()])
    land_points = coast_path.contains_points(points)
    grid = points[land_points]
    x = (grid[:, 0] - 14) * 88.3
    y = (grid[:, 1] - 37.5) * 110.57
    return grid, np.column_stack([x, y])


def refine_pass(sat, ts, p, margin_s, step_s=1,  bbox=KEEP_BBOX):
    """Re-sample one pass at step_s (1 s -> points ~7 km apart) inside its own short
    time window, so the 10 km circles merge into a continuous 20 km strip.
    Only a few hundred points per pass, instead of 1 s over the whole period."""
    t0 = p['t'][0].utc_datetime() - timedelta(seconds=margin_s)
    n = int((p['t'][-1].utc_datetime() - t0).total_seconds()) + margin_s
    t, lat, lon, descending = ground_track_window(sat, ts, t0, n, step_s)
    lon_min, lon_max, lat_min, lat_max = bbox
    keep = descending & (lat >= lat_min) & (lat <= lat_max) & (lon >= lon_min) & (lon <= lon_max)
    return {"t": t[keep], "lat": lat[keep], "lon": lon[keep]}


def ground_track_window(sat, ts, t0, seconds, step_s):
    """Like ground_track, but for a short window starting at any datetime t0."""
    t = ts.utc(t0.year, t0.month, t0.day, t0.hour, t0.minute, t0.second + np.arange(0, seconds, step_s))
    lat, lon = wgs84.latlon_of(sat.at(t))
    lat_deg, lon_deg = lat.degrees, lon.degrees
    descending = np.insert(np.diff(lat_deg) < 0, 0, False)
    return t, lat_deg, lon_deg, descending

def pass_strips(grid_xy, passes, half_width_km=HALF_WIDTH_KM):
    """One row per pass, one column per grid point: True = this pass images this point."""
    strips = np.zeros((len(passes), len(grid_xy)), dtype=bool)
    for k, p in enumerate(passes):
        x = (p['lon'] - 14) * 88.3
        y = (p['lat'] - 37.5) * 110.57
        d = np.hypot(grid_xy[:, 0:1] - x[None, :], grid_xy[:, 1:2] - y[None, :])
        strips[k] = d.min(axis=1) <= half_width_km
    return strips


def save_cache(path, strips, pass_day, grid, track_lon, track_lat, settings):
    np.savez_compressed(path, strips=strips, pass_day=pass_day, grid=grid,
                        track_lon=track_lon, track_lat=track_lat, settings=np.array(settings))


def load_cache(path, settings):
    """Returns (strips, pass_day, grid, track_lon, track_lat), or None if missing / other settings."""
    if not path.exists():
        return None
    c = np.load(path)
    if str(c['settings']) != settings:
        print("  cache was made with different settings - recomputing")
        return None
    print(f"  loaded {path.name}")
    return c['strips'], c['pass_day'], c['grid'], c['track_lon'], c['track_lat']


def report_coverage(pass_day, history, grid, start):
    print(f"\nSTEP 4 - coverage of Sicily ({len(grid)} land points, 2 km grid)")
    print(f"  {'#':<4} {'date':<11} {'covered [%]':>11}")
    for k, (d, h) in enumerate(zip(pass_day, history), start=1):
        print(f"  {k:<4} {start + timedelta(days=float(d)):%Y-%m-%d} {h:11.1f}")

def plot_coverage(grid, covered, track_lon, track_lat, n_passes, coast, bbox=KEEP_BBOX):
    """Sicily map: grey = not imaged yet, orange = imaged; green = pass tracks."""
    lon_min, lon_max, lat_min, lat_max = bbox
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(grid[~covered, 0], grid[~covered, 1], s=2, c='lightgrey', label='not imaged')
    ax.scatter(grid[covered, 0], grid[covered, 1], s=2, c='orange', label='imaged')
    ax.scatter(track_lon, track_lat, s=1, c='green', label='pass tracks')
    ax.plot(np.append(coast[:, 1], coast[0, 1]), np.append(coast[:, 0], coast[0, 0]), c='black', lw=1)
    ax.set_xlim(lon_min, lon_max)
    ax.set_ylim(lat_min, lat_max)
    ax.set_aspect(1.26)
    ax.set_xlabel('Longitude (degrees)')
    ax.set_ylabel('Latitude (degrees)')
    ax.set_title(f'Sicily coverage after {n_passes} passes: {covered.mean() * 100:.1f}%')
    ax.legend(loc='upper right', markerscale=4)


def track_sample_mask(n_samples, step_s, period_min, max_tracks=50):
    """Selects which samples to draw on the world map.
    <= max_tracks orbits in the data: all of them.
    More: max_tracks one-orbit windows, evenly spaced over the whole period.
    Returns the mask and the number of tracks drawn."""
    t_s = np.arange(n_samples) * step_s                  # seconds since the start
    period_s = period_min * 60
    total_orbits = t_s[-1] / period_s
    if total_orbits <= max_tracks:
        return np.ones(n_samples, dtype=bool), int(np.ceil(total_orbits))
    every_s = t_s[-1] / max_tracks                       # spacing between drawn orbits
    return (t_s % every_s) < period_s, max_tracks

def sampled_ground_track(sat, ts, start, days, period_min, max_tracks=50, step_s=30):
    """Only the orbits drawn on the world map: max_tracks one-orbit windows spread over the period.
    A few thousand points instead of the full track - fast enough to recompute every run."""
    period_s = period_min * 60
    total_s = days * 86400
    n_tracks = min(max_tracks, int(total_s // period_s))
    starts = np.linspace(0, total_s - period_s, n_tracks)          # start of each drawn orbit [s]
    offsets = np.arange(0, period_s, step_s)                       # samples within one orbit
    secs = (starts[:, None] + offsets[None, :]).ravel()
    t = ts.utc(start.year, start.month, start.day, 0, 0, secs)
    lat, lon = wgs84.latlon_of(sat.at(t))
    lat, lon = lat.degrees, lon.degrees
    descending = np.insert(np.diff(lat) < 0, 0, False)
    descending[::len(offsets)] = False                             # first sample of each orbit has no direction
    return lat, lon, descending, n_tracks

def plot_ground_track(lat, lon, descending, n_tracks, track_lon, track_lat, coast, bbox=KEEP_BBOX):
    """World map of sampled orbits + inset with the refined pass tracks over Sicily."""
    lon_min, lon_max, lat_min, lat_max = bbox
    ascending = ~descending
    ascending[0] = False

    fig, ax = plt.subplots(figsize=(14, 8))
    ax.set_xlabel('Longitude (degrees)')
    ax.set_ylabel('Latitude (degrees)')
    ax.set_title(f'SpaceSicily-1 ground track - {n_tracks} orbits shown')
    ax.scatter(lon[ascending], lat[ascending], s=1, c='red', label='Ascending (night)')
    ax.scatter(lon[descending], lat[descending], s=1, c='green', label='Descending (day)')
    ax.add_patch(plt.Rectangle((lon_min, lat_min), lon_max - lon_min, lat_max - lat_min,
                               fill=False, edgecolor='blue', linewidth=2, label='Sicily'))
    ax.legend(loc='upper left')

    axins = ax.inset_axes([0.05, 0.05, 0.25, 0.25])
    axins.scatter(track_lon, track_lat, s=1, c='green')          # refined passes, from the cache
    axins.plot(np.append(coast[:, 1], coast[0, 1]), np.append(coast[:, 0], coast[0, 0]),
               c='black', linewidth=1)
    axins.set_xlim(lon_min, lon_max)
    axins.set_ylim(lat_min, lat_max)
    axins.set_aspect(1.26)
    axins.set_facecolor('white')                                 # readable on top of the dense map
    axins.set_zorder(10)
    axins.tick_params(labelsize=8)
    for lbl in axins.get_xticklabels() + axins.get_yticklabels():
        lbl.set_bbox(dict(facecolor='white', edgecolor='none', pad=1))
    ax.indicate_inset_zoom(axins, edgecolor='black')

def monte_carlo(strips, pass_day, cloud_prob=CLOUD_PROB, n_runs=N_RUNS, target=TARGET_PCT, seed=0):
    """Each run: every pass is cloudy with probability cloud_prob (its strip doesn't count).
    Returns the day each run reaches the target (NaN = never) and all coverage curves."""
    rng = np.random.default_rng(seed)
    days_to_target = np.full(n_runs, np.nan)
    curves = np.zeros((n_runs, len(pass_day)))
    for r in range(n_runs):
        clear = rng.random(len(pass_day)) >= cloud_prob
        curves[r] = np.logical_or.accumulate(strips & clear[:, None], axis=0).mean(axis=1) * 100
        hit = np.nonzero(curves[r] >= target)[0]
        if len(hit):
            days_to_target[r] = pass_day[hit[0]]
    return days_to_target, curves


def report_monte_carlo(days_to_target, cloud_prob=CLOUD_PROB, target=TARGET_PCT):
    ok = days_to_target[~np.isnan(days_to_target)]
    n = len(days_to_target)
    print(f"\nSTEP 5 - Monte Carlo: {n} runs, {cloud_prob:.0%} of passes cloudy")
    print(f"  reached {target:.0f}% in {len(ok)}/{n} runs")
    if len(ok):
        print(f"  median days to {target:.0f}%   : {np.median(ok):.0f}")
        print(f"  best / worst run       : {ok.min():.0f} / {ok.max():.0f}")
    if len(ok) >= 0.9 * n:
        print(f"  90th percentile        : {np.nanpercentile(days_to_target, 90):.0f}")
    else:
        print("  90th percentile        : beyond the simulated period")


def plot_monte_carlo(curves, pass_day, history, target=TARGET_PCT):
    fig, ax = plt.subplots(figsize=(10, 5))
    for c in curves:
        ax.step(pass_day, c, where='post', color='steelblue', alpha=0.08)
    ax.step(pass_day, np.median(curves, axis=0), where='post', color='navy', lw=2, label='median, with clouds')
    ax.step(pass_day, history, where='post', color='orange', lw=2, label='no clouds')
    ax.axhline(target, color='red', ls='--', lw=1, label=f'{target:.0f}% target')
    ax.set_xlabel('days from start')
    ax.set_ylabel('Sicily covered [%]')
    ax.set_title(f'Coverage with {CLOUD_PROB:.0%} cloudy passes - {len(curves)} runs')
    ax.grid(alpha=0.3)
    ax.legend()


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    COVERAGE_START = datetime(2027, 1, 1, tzinfo=timezone.utc)
    COVERAGE_DAYS = 720
    TRACK_STEP_S = 60
    t0 = time.perf_counter()
    ts = load.timescale()

    # Steps 1-2
    sat, period = build_satellite(ts)
    check_descending_node(sat, ts, period)
    passes = predict_passes(sat, ts)
    report_passes(passes)

    # Step 3
    report_eclipses(sat, ts, period)

 
    # Step 4 - coverage (slow part cached on disk)
    coast, coast_path = load_sicily()
    settings = (f"{COVERAGE_START:%Y-%m-%d}|{COVERAGE_DAYS}|{TRACK_STEP_S}|"
                f"{DETECT_BBOX}|{KEEP_BBOX}|{HALF_WIDTH_KM}|v2")      # v2: cache now holds tracks
    cached = load_cache(CACHE_FILE, settings)
    if cached is None:
        t, lat, lon, descending = ground_track(sat, ts, COVERAGE_START, COVERAGE_DAYS, TRACK_STEP_S)
        sicily_passes = find_sicily_passes(t, lat, lon, descending, bbox=DETECT_BBOX)
        refined = [refine_pass(sat, ts, p, TRACK_STEP_S) for p in sicily_passes]
        refined = [p for p in refined if len(p['lat']) > 0]
        grid, grid_xy = make_land_grid(coast_path)
        strips = pass_strips(grid_xy, refined)
        pass_day = np.array([(p['t'][0].utc_datetime() - COVERAGE_START).total_seconds() / 86400
                             for p in refined])
        track_lon = np.concatenate([p['lon'] for p in refined])
        track_lat = np.concatenate([p['lat'] for p in refined])
        save_cache(CACHE_FILE, strips, pass_day, grid, track_lon, track_lat, settings)
        
    else:
        strips, pass_day, grid, track_lon, track_lat = cached

    lat_s, lon_s, desc_s, n_tracks = sampled_ground_track(sat, ts, COVERAGE_START, COVERAGE_DAYS, period)
    plot_ground_track(lat_s, lon_s, desc_s, n_tracks, track_lon, track_lat, coast)

    history = np.logical_or.accumulate(strips, axis=0).mean(axis=1) * 100   # no clouds
    report_coverage(pass_day, history, grid, COVERAGE_START)
    plot_coverage(grid, strips.any(axis=0), track_lon, track_lat, len(pass_day), coast)

    # Step 5 - Monte Carlo with clouds
    days_to_target, curves = monte_carlo(strips, pass_day)
    report_monte_carlo(days_to_target)
    plot_monte_carlo(curves, pass_day, history)
    print(f"  Time elapsed: {time.perf_counter() - t0:.1f} s")
    plt.show()
   