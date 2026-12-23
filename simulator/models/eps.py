"""

Electrical power subsystem model: battery, solar arrays, power switches.

"""
from __future__ import annotations
from datetime import datetime


import numpy
import config


class Eps:
    def __init__(self, start, sunlit, batt_temp) -> None:
        # Battery
        self.batt_v: float = 8.0        # Battery voltage, [V]
        self.batt_i: float = 0.5        # Battery Current, [A]
        self.batt_soc: float = 95.0          # Battery SOC, [%]
        self.batt_t: float = batt_temp       # Battery temp [C]
        self.sa_pwr: float = 12.0       # Solar array power [W]
        self.sunlit: bool = sunlit        # Sunlit
        self.pwr_cons: float = 6.0      # Power consumption [W]
        self.sw_states: int = 0b101100  # Unit power switches: wheels|heater|GNSS|star tracker|S-band|camera|
        self.lcl_trips: int = 0         # Current limiter trips since reset   
        self.sa_factor: float= 1.0      # Failure injection
        


    def set_switch(self, bit: int, on: bool) -> None:
        if on:
            self.sw_states |= (1 << bit)       # e.g. set bit 4  (OR with 0b010000)
        else:
            self.sw_states &= ~(1 << bit)      # e.g. clear bit 4 (AND with 0b101111)



    def step(self, now: datetime, dt: float, sunlit: bool, batt_temp: float, heater_sw: bool) -> None:
        """Advance the power model by dt seconds."""
        self.set_switch(4 , heater_sw)
        self.sunlit = sunlit
        
        P_sa = 0.0
        P_load = config.BASE_POWER + sum(
            power for bit, power in config.SW_STATE_POWER.items()
            if (self.sw_states >> bit) & 1
        )
        if sunlit and self.batt_soc<100.0:
            P_sa = config.SA_POWER_SUNLIT*self.sa_factor #[W]
        elif sunlit and self.batt_soc>= 100.0:
            P_sa = min(P_load, config.SA_POWER_SUNLIT * self.sa_factor)
        else:
            P_sa = 0.0 #[W]
        
        P_batt= P_sa - P_load #[W]
        
        E_batt = self.batt_soc*config.BATT_CAPACITY/100 +  P_batt * dt / 3600 #[Wh] if dt is 1 sec
        
        self.sa_pwr = P_sa
        self.pwr_cons = P_load
        self.batt_i = P_batt/self.batt_v
        self.batt_soc = min(100.0,E_batt/config.BATT_CAPACITY*100)
        self.batt_soc = max(0.0, self.batt_soc)
        self.batt_v = numpy.interp(self.batt_soc, [0, 10, 20, 50, 80, 100], [6.0, 7.0, 7.3, 7.6, 7.9, 8.25])
        self.batt_t = batt_temp # from thermal module
        

