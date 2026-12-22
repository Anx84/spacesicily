from datetime import timedelta

import config, ccsds
from models import Spacecraft
import obsw

sc = Spacecraft(config.SIM_START)
obsw = obsw.OnboardSoftware(sc)

now = config.SIM_START
dt = 5.0                                   
i=0
sim_secs=480

def show_reports(obsw):
    for pkt in obsw.pop_tm():
        tm = ccsds.parse_tm(pkt)
        if tm["apid"] == config.APID["TC_VERIFICATION"]:
            print(f"  TM[{tm['service']},{tm['subtype']}]  {tm['data'].hex(' ')}")

if __name__ == "__main__":

    obsw.enter_mode(config.Mode.IMAGING)

    while i < int(sim_secs/dt) or not sc.thermal.heater:
        
        sc.step(now, dt)
        obsw.step(now, dt)


        if (i*dt)==240:
            print(f"Status after {dt*i/60:.2f} minutes")
            print(f"Camera status IMAGING: {sc.payload.camera_on}")
            print(f"ADCS mode IMAGING: {sc.adcs.mode}")
            print(f"Load: {sc.eps.pwr_cons:.2f}  with Heater: {sc.thermal.heater}")
            obsw.enter_mode(config.Mode.SAFE)

        now += timedelta(seconds=dt)
        i+=1

    # print min/max, and heater minutes per orbit = heater_seconds / 60 / 15.05
    print(f"Status after {dt*i/60:.2f} minutes")
    print(f"Camera status SAFE: {sc.payload.camera_on}")
    print(f"ADCS mode SAFE: {sc.adcs.mode}")
    print(f"Load: {sc.eps.pwr_cons:.2f} with Heater: {sc.thermal.heater}")

    i=0
    obsw.enter_mode(config.Mode.NOMINAL)
    while i < int(sim_secs/dt):
        
        sc.step(now, dt)
        obsw.step(now, dt)


        if (i*dt)==240:
            obsw.handle_tc(ccsds.build_tc(config.TC_APID, 8, 1, bytes([1, 3]),1), now)   
            print("\n TC SET MODE IMAGING")
            print("Mode:",obsw.obc_mode.name, "\n")
            show_reports(obsw)
            
        if (i*dt)==250:
            obsw.handle_tc(ccsds.build_tc(config.TC_APID, 8, 1, bytes([1, 4]),2), now)   
            print("\n TC DOWNLINK from IMAGING")
            print("Mode:",obsw.obc_mode.name, "\n")
            show_reports(obsw)

        if (i*dt)==260:
            obsw.handle_tc(ccsds.build_tc(config.TC_APID, 8, 1, bytes([7, 3]),3), now)   
            print("\n UNKNOWN FUNCTION")
            print("Mode:",obsw.obc_mode.name, "\n")
            show_reports(obsw)

        if (i*dt)==270:
            obsw.handle_tc(ccsds.build_tc(config.TC_APID, 8, 1, bytes([1, 9]),4), now)   
            print("\n INVALID MODE")
            print("Mode:",obsw.obc_mode.name, "\n")
            show_reports(obsw)
            

        now += timedelta(seconds=dt)
        i+=1

