from datetime import timedelta

import config
from models import Spacecraft

sc = Spacecraft(config.SIM_START)
now = config.SIM_START
sim_time_sec = 95.65*60
dt = 6.0                                   # same step as speed 60
max_mag_Z = float("-inf")
min_mag_Z = float("inf")

max_mag_X = float("-inf")
min_mag_X = float("inf")

max_alt = float("-inf")
min_alt = float("inf")

for i in range(int(sim_time_sec / dt)):   
    sc.step(now, dt)
    max_mag_Z = max (sc.adcs.mag_z, max_mag_Z)
    max_mag_X = max (sc.adcs.mag_x, max_mag_X)
    min_mag_Z = min (sc.adcs.mag_z, min_mag_Z)
    min_mag_X = min (sc.adcs.mag_x, min_mag_X)
    max_alt = max (sc.adcs.gnss_alt, max_alt)
    min_alt = min (sc.adcs.gnss_alt, min_alt)
    now += timedelta(seconds=dt)
        
print(f"Max alt: {max_alt}, Min alt: {min_alt}")
print(f"Max mag X: {max_mag_X}, Min mag X: {min_mag_X}")
print(f"Max mag Z: {max_mag_Z}, Min mag Z: {min_mag_Z}")
print(f"Simulation time[mins]: {sim_time_sec/60}")
    