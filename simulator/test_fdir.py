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

obsw.enter_mode(config.Mode.IMAGING)
tc1 = ccsds.build_tc(config.TC_APID,8,1,bytes([1,2]),1) # injects set mode nominal
tc2 = ccsds.build_tc(config.TC_APID,8,1,bytes([1,2]),2) # injects set mode nominal
tc3 = ccsds.build_tc(config.TC_APID,8,1,bytes([1,3]),3) # injects set mode imaging


while i < 180:
    sc.step(now, dt)
    obsw.step(now, dt)
    
    if i==60:
        sc.eps.batt_soc = 79.0

    if i==80:
        sc.eps.batt_soc = 69.0



    if i == 120:
        obsw.enter_mode(config.Mode.NOMINAL)

    if i ==140:
        sc.eps.batt_soc = 69.0


    if i == 142:
        print("SETTING NOMINAL FROM SAFE AT LOW SOC")
        obsw.handle_tc(tc1,now)
    
    if i==61 or i==81 or i==141:
        print(f"Step {i}")
        print("Mode: ", obsw.obc_mode.name)
        print("Switch word: ", bin(sc.eps.sw_states) )       

    if i==143:
        print(f"Step {i}", "seq_count 1")
        print("Mode: ", obsw.obc_mode.name)
        obsw.sc.eps.batt_soc = 92.0

    if i==144:
        obsw.handle_tc(tc2,now)

    if i == 145:
        print(f"Step {i}", "seq_count 2")
        print("Mode: ", obsw.obc_mode.name)
        obsw.sc.eps.batt_soc = 79.0

    if i ==146:
        obsw.handle_tc(tc3,now)

    if i==147:
        print(f"Step {i}", "seq_count 3")
        print("Mode: ", obsw.obc_mode.name)

        
    
    now += timedelta(seconds=dt)
    i+=1


for pkt in obsw.pop_tm():
    tm = ccsds.parse_tm(pkt)
    if tm["apid"]==config.APID["TC_VERIFICATION"]:
        print(tm["apid"], (tm["service"], tm["subtype"]), tm["data"].hex(" "))

