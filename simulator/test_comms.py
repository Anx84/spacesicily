from datetime import timedelta

import config
from models import Spacecraft

sc = Spacecraft(config.SIM_START)
now = config.SIM_START
dt = 6.0                                   # same step as speed 60
max_sb_T = float("-inf")
min_sb_T = float("inf")
sb_on_counter = 0
i=0

while sb_on_counter < int(360/dt):
    
    sc.step(now, dt)
    max_sb_T=max(sc.comms.sb_temp,max_sb_T)
    min_sb_T=min(sc.comms.sb_temp,min_sb_T)
    
    if i * dt > 6 * 600 and not sc.comms.sb_tx_on:
        sc.eps.set_switch(1, True)
    
    if sc.comms.sb_tx_on:
        sb_on_counter += 1

    now += timedelta(seconds=dt)
    i+=1

# print min/max, and heater minutes per orbit = heater_seconds / 60 / 15.05
print(f"S-Band Temp MAX= {max_sb_T}  MIN = {min_sb_T}")
print(f"S-band transmitter on time [mins]= {sb_on_counter*dt/60}")