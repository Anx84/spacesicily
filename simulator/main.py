"""
SpaceSicily-1 spacecraft simulator: entry point and simulation clock.

Run from this folder:
    python main.py                 # real time
    python main.py --speed 60      # one simulated minute per real second
    python main.py --sa-fail 10 0  # solar array fails 10 sim minutes after start
    python main.py --sa-fail 10 0.3 --sa-restore 120   # degraded, repaired later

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
                   help=f"simulated seconds per real second (default {config.DEFAULT_SPEED:g})")
    p.add_argument("--tm-host", default=config.TM_HOST)
    p.add_argument("--tm-port", type=int, default=config.TM_PORT)
    p.add_argument("--tc-host", default=config.TC_HOST)
    p.add_argument("--tc-port", type=int, default=config.TC_PORT)
    # Failure injection: simulator-side only. The onboard software never reads
    # sa_factor; it only sees the effects (solar array power, state of charge).
    p.add_argument("--sa-fail", nargs=2, type=float, metavar=("MINUTES", "FACTOR"),
                   help="after MINUTES of sim time, scale the solar array power by FACTOR (0 = total loss)")
    p.add_argument("--sa-restore", type=float, metavar="MINUTES",
                   help="after MINUTES of sim time, set the solar array back to nominal")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    link = UdpLink(args.tm_host, args.tm_port, args.tc_host, args.tc_port)
    spacecraft = Spacecraft(config.SIM_START)
    obsw = OnboardSoftware(spacecraft)

    sim_time = config.SIM_START
    dt = timedelta(seconds=config.TICK_REAL_S * args.speed)

    # Scheduled failure events: (sim time, sa_factor, description)
    failures = []
    if args.sa_fail:
        minutes, factor = args.sa_fail
        failures.append((config.SIM_START + timedelta(minutes=minutes), factor,
                         f"solar array failure, factor {factor:g}"))
    if args.sa_restore is not None:
        failures.append((config.SIM_START + timedelta(minutes=args.sa_restore), 1.0,
                         "solar array restored"))
    failures.sort(key=lambda f: f[0])

    print(f"SpaceSicily-1 simulator, speed x{args.speed:g}. "
          f"TM -> {args.tm_host}:{args.tm_port}, TC <- {args.tc_host}:{args.tc_port}. Ctrl+C to stop.")
    next_tick = time.monotonic()
    try:
        while True:
            for raw in link.poll():
                obsw.handle_tc(raw, sim_time)

            while failures and sim_time >= failures[0][0]:
                _, factor, text = failures.pop(0)
                spacecraft.eps.sa_factor = factor
                print(f"\n[{sim_time:%H:%M:%S}] INJECTED: {text}")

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
