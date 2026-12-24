from datetime import datetime, timezone, timedelta
import ccsds, config
from models import Spacecraft
from obsw import OnboardSoftware

sc = Spacecraft(config.SIM_START)
now = config.SIM_START
dt = 10.0
i = 0
contact_before_dt = sc.orbit.gs_in_contact
AOS_time = now
LOS_time = now
max_el = 0.0
s= 30
while i < 8640:

    sc.step(now, dt)
    
    if sc.orbit.gs_in_contact != contact_before_dt:
        if sc.orbit.gs_in_contact == True:            
            AOS_time = now
            
        else:
            LOS_time = now
            duration =  LOS_time - AOS_time
            print(f"AOS {AOS_time.strftime('%H:%M:%S')} - LOS {LOS_time.strftime('%H:%M:%S')} - Duration {duration.total_seconds()/60:.2f} - Max.El {max_el:.2f}")
            max_el = 0.0
            s= 30

    if sc.orbit.gs_in_contact == True:
        max_el = max(sc.orbit.sat_elevation, el, max_el)

    if sc.orbit.gs_in_contact == True and now > AOS_time+timedelta(seconds=s):
        print(f" Time {sc.time.strftime('%H:%M:%S')} - Elevation {sc.orbit.sat_elevation:.1f} - Range {sc.orbit.sat_range_km:.1f} - RSSI {sc.comms.uhf_rssi:.1f}")
        s+=30

    if i==1400:
        print(f"Out of contact RSSI: {sc.comms.uhf_rssi}")
    

    now += timedelta(seconds=dt)
    i+=1
    contact_before_dt = sc.orbit.gs_in_contact
    el = sc.orbit.sat_elevation


