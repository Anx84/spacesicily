"""
Physical models of SpaceSicily-1.                     *** ANDREA'S PART ***

`Spacecraft` holds one object per subsystem model. Models only know physics:
they never build packets and never decide modes (that is the OBSW's job).
"""
from __future__ import annotations

from datetime import datetime
from models import eps


class Spacecraft:
    def __init__(self, start: datetime):
        self.time = start
        self.eps = eps.Eps()
        

        # TODO (week 1): self.eps = Eps(...)   -> models/eps.py, dummy values first
        # TODO (week 2): orbit, adcs, thermal, comms, payload

    def step(self, now: datetime, dt: float) -> None:
        """Advance every model by dt seconds.

        Order matters: orbit first (sunlit?), then power (needs sunlit),
        then thermal (needs sunlit and which units are on).
        """
        self.time = now
        self.eps.step(now, dt)
