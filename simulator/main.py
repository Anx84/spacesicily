"""
SpaceSicily-1 spacecraft simulator: entry point and simulation clock.

Run from this folder:
    python main.py                 # real time
    python main.py --speed 60      # one simulated minute per real second

Each loop iteration ("tick"):
    1. collect the TCs that arrived and hand them to the onboard software
    2. advance the physical models by dt (orbit, battery, temperatures...)
    3. let the onboard software run (modes, housekeeping, monitoring...)
    4. send the TM packets it produced
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import timedelta

import config
from link import UdpLink
from models import Spacecraft
from obsw import OnboardSoftware


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SpaceSicily-1 spacecraft simulator")
    p.add_argument("--speed", type=float, default=config.DEFAULT_SPEED,
                   help="simulated seconds per real second (default 1)")
    p.add_argument("--tm-host", default=config.TM_HOST)
    p.add_argument("--tm-port", type=int, default=config.TM_PORT)
    p.add_argument("--tc-host", default=config.TC_HOST)
    p.add_argument("--tc-port", type=int, default=config.TC_PORT)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    link = UdpLink(args.tm_host, args.tm_port, args.tc_host, args.tc_port)
    spacecraft = Spacecraft(config.SIM_START)
    obsw = OnboardSoftware(spacecraft)

    sim_time = config.SIM_START
    dt = timedelta(seconds=config.TICK_REAL_S * args.speed)

    print(f"SpaceSicily-1 simulator, speed x{args.speed:g}. "
          f"TM -> {args.tm_host}:{args.tm_port}, TC <- {args.tc_host}:{args.tc_port}. Ctrl+C to stop.")
    next_tick = time.monotonic()
    try:
        while True:
            for raw in link.poll():
                obsw.handle_tc(raw, sim_time)

            spacecraft.step(sim_time, dt.total_seconds())
            obsw.step(sim_time, dt.total_seconds())

            for packet in obsw.pop_tm():
                link.send(packet)

            sim_time += dt
            sys.stdout.write(f"\r{sim_time:%Y-%m-%d %H:%M:%S} UTC  "
                             f"TM sent {link.tm_sent}  TC received {link.tc_received}   ")
            sys.stdout.flush()

            # Keep a steady rhythm: sleep until the next tick is due.
            next_tick += config.TICK_REAL_S
            time.sleep(max(0.0, next_tick - time.monotonic()))
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        link.close()


if __name__ == "__main__":
    main()
