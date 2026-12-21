from datetime import datetime, timezone, timedelta
import ccsds, config
from models import Spacecraft
from obsw import OnboardSoftware

sc = Spacecraft(config.SIM_START)
obsw = OnboardSoftware(sc)
now = config.SIM_START
dt = config.TICK_REAL_S
i = 0
setGNSS = False

obsw.handle_tc(ccsds.build_tc(config.TC_APID, 17, 1), now)          # good ping
obsw.handle_tc(ccsds.build_tc(config.TC_APID, 17, 1)[:-1], now)     # corrupted: 1 byte missing
obsw.handle_tc(ccsds.build_tc(config.TC_APID, 8, 1), now) 


while i < 310:
    sc.step(now, dt)
    obsw.step(now, dt)

    if i>10 and not setGNSS:
        key = next((k for k, v in config.TIME_SOURCES.items() if v == obsw.obc_time_src), None)
        print("Time Source Initial", key)
        sc.eps.set_switch(3,False)
        setGNSS = True
    
    now += timedelta(seconds=dt)

    i+=1

for pkt in obsw.pop_tm():
    tm = ccsds.parse_tm(pkt)
    #print(tm["apid"], (tm["service"], tm["subtype"]), tm["data"].hex(" "))

print("Accepted TC count: ",obsw.obc_tc_acc_count)
print("Rejected TC count: ",obsw.obc_tc_rej_count )
key = next((k for k, v in config.TIME_SOURCES.items() if v == obsw.obc_time_src), None)
print("Time Source:", key)