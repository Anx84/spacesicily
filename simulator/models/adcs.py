"""

ADCS model

"""

import config
from math import sin,cos,radians


class Adcs:
    def __init__(self) -> None:
        self.mode: int = config.ADCS_MODE["SUN_POINT"]
        self.att_err: float = 0.3  #[deg]
        self.rate: float = 0.00    #[deg/s]
        self.rw1_spd: int= 1500       #[rpm]
        self.rw2_spd: int= -800       #[rpm]
        self.rw3_spd: int= 300       #[rpm]
        self.mag_x: float = 0.0    #[nT]
        self.mag_y: float = 0.0    #[nT]
        self.mag_z: float = 0.0    #[nT]
        self.sun_angle: float = 5.0 #[deg]
        self.st_valid: bool= False  # EPS switch bit 2
        self.gnss_fix: bool = False      # EPS switch bit 3
        self.gnss_lat: float = 0.0      #[deg]
        self.gnss_lon: float = 0.0      #[deg]
        self.gnss_alt: float = 550.0      #[km]

    def step(self, now, dt, sw, orbit) -> None:
        self.st_valid = (sw >> 2) & 1
        self.gnss_fix = (sw >> 3) & 1
        if self.mode == config.ADCS_MODE["SUN_POINT"]:
            self.rate = 0.01
        elif self.mode == config.ADCS_MODE["NADIR"]:
            self.rate = 0.063
        self.mag_x = config.B0*cos(radians(orbit.lat))  #(north component)
        self.mag_z = 2*config.B0*sin(radians(orbit.lat))  #(downward component)
        self.gnss_lat = orbit.lat
        self.gnss_lon = orbit.lon
        self.gnss_alt = orbit.alt
