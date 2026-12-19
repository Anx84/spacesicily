from datetime import timedelta

import config
from models import Spacecraft

sc = Spacecraft(config.SIM_START)
now = config.SIM_START
dt = 6.0                                   # same step as speed 60
max_sa_T = float("-inf")
min_sa_T = float("inf")
max_batt_T=float("-inf")
min_batt_T= float("inf")
heat_on_counter = 0

for i in range(int(86400 / dt)):           # one simulated day
    sc.step(now, dt)
    max_sa_T=max(sc.thermal.panel_t,max_sa_T)
    min_sa_T=min(sc.thermal.panel_t,min_sa_T)
    if i * dt > 6 * 3600:
        max_batt_T=max(sc.thermal.battery_t,max_batt_T)
        min_batt_T=min(sc.thermal.battery_t,min_batt_T)
    if sc.thermal.heater:
        heat_on_counter += 1

    now += timedelta(seconds=dt)

# TODO: print min/max, and heater minutes per orbit = heater_seconds / 60 / 15.05
print(f"Solar Array Temp MAX= {max_sa_T}  MIN = {min_sa_T}")
print(f"Battery Temp MAX= {max_batt_T}  MIN = {min_batt_T}")
print(f"Heater on time [mins]= {heat_on_counter*dt/60}")