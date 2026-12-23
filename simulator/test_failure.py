from datetime import datetime, timezone, timedelta
import ccsds, config
from models import Spacecraft
from obsw import OnboardSoftware

sc = Spacecraft(config.SIM_START)
obsw = OnboardSoftware(sc)
now = config.SIM_START
dt = 10.0
i = 0


obsw.sc.eps.batt_soc = 100
obsw.sc.eps.sa_factor = 0.0 # SA not working
obsw.enter_mode(config.Mode.IMAGING)

def to_mins_since_sim_start(time: float) -> float:
    return (time -(config.SIM_START-config.MISSION_EPOCH).total_seconds())/60


while i < 1080: # 3h simulation
    sc.step(now, dt)
    obsw.step(now, dt)
    if i<10:
        print(obsw.sc.eps.sa_pwr,obsw.sc.eps.batt_soc)


    now += timedelta(seconds=dt)
    i+=1

for pkt in obsw.pop_tm():
    tm = ccsds.parse_tm(pkt)
    if tm["apid"]==config.APID["EVENTS"]:
        print(tm["apid"], (tm["service"], tm["subtype"]), f"{to_mins_since_sim_start(tm["time_s"]):.2f}", tm["data"].hex(" "))

obsw.sc.eps.sa_factor = 1.0 # SA restored


while obsw.sc.eps.batt_soc<90 and i<15000:
    sc.step(now, dt)
    obsw.step(now, dt)
    
    if obsw.sc.eps.batt_soc >=87:
        print(obsw.obc_mode.name)
        break

    now += timedelta(seconds=dt)
    i+=1

print(f"Final SOC: {obsw.sc.eps.batt_soc}")