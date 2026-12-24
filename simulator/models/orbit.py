"""

Orbit engine gives exact position of the sat and sunlit/eclipse info

"""

import math
from datetime import datetime, timedelta, timezone
from sgp4.api import Satrec, WGS72
from skyfield.api import EarthSatellite, load, wgs84

from pathlib import Path as FilePath

import config

# ---------------------------------------------------------------------------
# Mission parameters (from the ConOps)
# ---------------------------------------------------------------------------
ALTITUDE_KM = 550.0          # orbit altitude
LTDN_HOURS = 10.5            # local time of descending node: 10:30
EPOCH = datetime(2027, 1, 1, 0, 0, 0, tzinfo=timezone.utc)   # arbitrary "launch" epoch
EPH_PATH = FilePath(__file__).parents[2] / "de421.bsp"

# ---------------------------------------------------------------------------
# Physical constants
# ---------------------------------------------------------------------------
MU = 398600.4418             # Earth's gravitational parameter [km^3/s^2]
RE = 6378.137                # Earth's equatorial radius [km]
J2 = 1.08262668e-3           # Earth's oblateness coefficient
YEAR_S = 365.2422 * 86400    # tropical year [s]




def _sun_synchronous_inclination(a_km):
    """Inclination at which J2 makes the orbit plane turn 360° per year,
    i.e. it follows the Sun: that's what 'sun-synchronous' means."""
    n = math.sqrt(MU / a_km**3)                          # mean motion [rad/s]
    raan_rate_needed = 2 * math.pi / YEAR_S              # [rad/s]
    cos_i = -raan_rate_needed / (1.5 * n * J2 * (RE / a_km) ** 2)
    return math.degrees(math.acos(cos_i))

def _mean_sun_right_ascension_deg(dt_utc):
    """Right ascension of the 'mean Sun' (low-precision formula, good to ~0.01°).
    Local mean solar time is measured relative to this."""
    jd = dt_utc.timestamp() / 86400.0 + 2440587.5
    n = jd - 2451545.0
    return (280.460 + 0.9856474 * n) % 360.0

def _raan_for_ltdn(dt_utc, ltdn_hours):
    """The descending node at 10:30 means the ascending node is at 22:30.
    Each hour of local time away from noon = 15° away from the Sun's direction."""
    ltan = (ltdn_hours + 12.0) % 24.0
    return (_mean_sun_right_ascension_deg(dt_utc) + (ltan - 12.0) * 15.0) % 360.0


# outside: pure construction, called once

def _build_satellite(ts):
    a = RE + ALTITUDE_KM
    inc = _sun_synchronous_inclination(a)
    raan = _raan_for_ltdn(EPOCH, LTDN_HOURS)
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
    return EarthSatellite.from_satrec(sat, ts), period_min

class Orbit: 
    #  loads ts, ephemeris; calls _build_satellite(ts)
    def __init__(self, start: datetime) -> None:
        self.ts  = load.timescale()
        self.eph = load(str(EPH_PATH))
        self.sat, self.period_min = _build_satellite(self.ts)
        self.sunlit = True
        self.lat = 0.0
        self.lon = 0.0
        self.alt = 0.0
        self._next_update = start + timedelta(seconds=config.ORBIT_UPDATE_S)
        self.station = wgs84.latlon(latitude_degrees=config.GS_LAT,longitude_degrees=config.GS_LON, elevation_m=config.GS_ALT_M)
        self.sat_elevation = 0.0 # degrees
        self.sat_range_km  = 2000.0 # km
        self.gs_in_contact: bool = False
        
        self._update(start)
        


    #  public: decides whether it's time to update
    def step(self, now: datetime, dt: float) -> None:
        ct = now + timedelta(seconds = dt)
        if ct >= self._next_update:
            self._next_update += timedelta(seconds=config.ORBIT_UPDATE_S)
            self._update(now)

        

    #   internal: computes sunlit, lat, lon, alt into self
    def _update(self, now):
        t=self.ts.from_datetime(now) # convert current time from datetime to skyfield time
        pos=self.sat.at(t) # calculate position of the satellite at a given time
        self.sunlit=bool(pos.is_sunlit(self.eph)) # answer wheter the sat is sunlit at a given time
        geo= wgs84.geographic_position_of(pos)
        self.lat = geo.latitude.degrees
        self.lon = geo.longitude.degrees
        self.alt = geo.elevation.km
        # computes parameters btw satellite and gs
        (elevation, az, slant) = (self.sat-self.station).at(t).altaz()
        self.sat_elevation= float(elevation.degrees) # type: ignore[arg-type]
        self.sat_range_km = float(slant.km) # type: ignore[arg-type]
        if self.sat_elevation > config.GS_MIN_ELEV_DEG:
            self.gs_in_contact = True
        else:
            self.gs_in_contact = False

        


    