from datetime import timedelta

import config
from models import Spacecraft

sc = Spacecraft(config.SIM_START)
now = config.SIM_START
dt = 6.0                                   # same step as speed 60
max_det_T = float("-inf")
min_det_T = float("inf")
cam_on_counter = 0
i=0

while cam_on_counter < int(1200/dt):
    
    sc.step(now, dt)
    max_det_T=max(sc.payload.det_temp,max_det_T)
    min_det_T=min(sc.payload.det_temp,min_det_T)
    
    if i * dt > 6 * 600 and not sc.payload.camera_on:
        sc.eps.set_switch(0, True)
    
    if sc.payload.camera_on:
        cam_on_counter += 1

    now += timedelta(seconds=dt)
    i+=1

# print min/max, and heater minutes per orbit = heater_seconds / 60 / 15.05
print(f"Detector Temp MAX= {max_det_T}  MIN = {min_det_T}")
print(f"Camera on time [mins]= {cam_on_counter*dt/60}")