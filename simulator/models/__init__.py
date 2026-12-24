"""
Physical models of SpaceSicily-1.                     *** ANDREA'S PART ***

`Spacecraft` holds one object per subsystem model. Models only know physics:
they never build packets and never decide modes (that is the OBSW's job).
"""
from __future__ import annotations

from datetime import datetime
from models import orbit, thermal, eps, payload, comms, adcs, obc


class Spacecraft:
    def __init__(self, start: datetime):
        self.time = start
        self.orbit = orbit.Orbit(self.time)
        self.thermal = thermal.Thermal()
        self.eps = eps.Eps(self.time, self.orbit.sunlit, self.thermal.battery_t)
        self.payload = payload.Payload()
        self.comms = comms.Comms()
        self.adcs = adcs.Adcs()
        self.obc = obc.Obc()
        

        # TODO (week 1): self.eps = Eps(...)   -> models/eps.py, dummy values first
        # TODO (week 2): orbit, adcs, thermal, comms, payload

    def step(self, now: datetime, dt: float) -> None:
        """Advance every model by dt seconds.

        Order matters: orbit first (sunlit?), then power (needs sunlit),
        then thermal (needs sunlit and which units are on).
        """
        self.time = now
        self.orbit.step(now, dt)
        self.thermal.step(now, dt, self.orbit.sunlit)
        self.eps.step(now, dt, self.orbit.sunlit, self.thermal.battery_t, self.thermal.heater)
        self.payload.step(now, dt, self.eps.sw_states)
        self.comms.step(now, dt, self.eps.sw_states, self.orbit.gs_in_contact, self.orbit.sat_range_km)
        self.adcs.step(now, dt, self.eps.sw_states, self.orbit)
        self.obc.step(now, dt, self.orbit.sunlit)
