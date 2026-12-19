"""

Thermal model

"""
from __future__ import annotations
import config

class Thermal:
    def __init__(self) -> None:
        self.panel_t: float = 20.0   # Initial solar array temp [C]
        self.battery_t: float = 15.0 # Initial battery temp [C]
        self.heater: bool = False    # Battery heater switch ON/OFF

    def step(self, now, dt, sunlit) -> None:
        
        if  self.battery_t < config.BATT_HEATER_ON:
            self.heater = True
        elif self.battery_t > config.BATT_HEATER_OFF:
            self.heater = False

        panel_eq = config.SA_EQ_TEMP_SUNLIT if sunlit else config.SA_EQ_TEMP_ECLIPSE
        if sunlit and not self.heater:
            batt_eq = config.BATT_EQ_TEMP_SUNLIT
        elif not sunlit and not self.heater:
            batt_eq = config.BATT_EQ_TEMP_ECLIPSE
        elif sunlit and self.heater:
            batt_eq = config.BATT_EQ_TEMP_SUNLIT_HEATER
        elif not sunlit and self.heater:
            batt_eq = config.BATT_EQ_TEMP_ECLIPSE_HEATER
        
        self.panel_t += (panel_eq - self.panel_t) * dt / config.SA_TAU
        self.battery_t += (batt_eq - self.battery_t) * dt / config.BATT_TAU