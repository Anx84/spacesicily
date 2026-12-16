from datetime import datetime, timezone, timedelta
import ccsds, config
from models import Spacecraft
from obsw import OnboardSoftware

obsw = OnboardSoftware(Spacecraft(config.SIM_START))
now = config.SIM_START
dt = config.TICK_REAL_S
i = 0

obsw.handle_tc(ccsds.build_tc(config.TC_APID, 17, 1), now)          # good ping
obsw.handle_tc(ccsds.build_tc(config.TC_APID, 17, 1)[:-1], now)     # corrupted: 1 byte missing
obsw.handle_tc(ccsds.build_tc(config.TC_APID, 8, 1), now) 

while i < 310:

    obsw.step(now, dt)
    now += timedelta(seconds=dt)
    i+=1

for pkt in obsw.pop_tm():
    tm = ccsds.parse_tm(pkt)
    print(tm["apid"], (tm["service"], tm["subtype"]), tm["data"].hex(" "))