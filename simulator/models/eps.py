"""

Electrical power subsystem model: battery, solar arrays, power switches.

"""
from __future__ import annotations
from datetime import datetime


class Eps:
    def __init__(self) -> None:
        # Battery
        self.batt_v: float = 8.0        # Battery voltage, [V]
        self.batt_i: float = 0.5        # Battery Current, [A]
        self.batt_soc: float = 95.0          # Battery SOC, [%]
        self.batt_t: float = 15.0       # Battery temp [C]
        self.sa_pwr: float = 12.0       # Solar array power [W]
        self.sunlit: bool = True        # Sunlit
        self.pwr_cons: float = 6.0      # Power consumption [W]
        self.sw_states: int = 0b101100  # Unit power switches: camera|S-band|star tracker|GNSS|heater|wheels
        self.lcl_trips: int = 0         # Current limiter trips since reset   

    def step(self, now: datetime, dt: float) -> None:
        """Advance the power model by dt seconds."""
        pass
