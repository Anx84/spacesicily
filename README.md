# SpaceSicily-1

SpaceSicily-1 is a fictional 3U CubeSat that photographs Sicily from a 550 km sun-synchronous orbit. This repository holds its operations concept, its orbit and coverage analysis, a Python simulator of the spacecraft, and the configuration of [Yamcs](https://yamcs.org), the mission control system that operates it.

It is a personal project to learn spacecraft operations by doing them, and it is still in progress. There is a short, illustrated introduction at [spacesicily.com](https://spacesicily.com).

![Sicily after 120 simulated imaging passes](coverage-ts60.png)

*Sicily after two simulated years: 120 daylight passes image 99.9 % of the island, assuming clear skies.*

## What works

- **Telemetry and commands:** the simulator and Yamcs exchange CCSDS packets with ECSS PUS-C headers over UDP, and commands are answered with verification reports.
- **Spacecraft models:** orbit and eclipse, power, thermal, attitude, payload, communications and onboard computer.
- **Mission database:** six housekeeping packets decoded in Yamcs with units, limits and alarms.
- **Mode changes:** the operator can command SAFE, NOMINAL, IMAGING and DOWNLINK. Illegal transitions are refused with a reason.
- **Battery protection:** the onboard software switches the payload off at 80 % charge and enters SAFE at 70 %, without waiting for the ground.

This is the battery during an injected solar array failure, as seen in Yamcs:

![Battery charge falling to SAFE mode and recovering after the array is restored](docs/img/fdir-battery-soc.png)

What is planned next, with dates, is in the [roadmap](SS1-Roadmap.md).

## Documents

| Document | Content |
| --- | --- |
| [Concept of Operations](SS1-ConOps.md) ([PDF](SS1-ConOps.pdf)) | Objectives, design decisions, modes, ground segment, scenarios |
| [Orbit, contact and coverage analysis](SS1-FD-TN-001_Orbit_Contact_Coverage_Analysis.md) ([PDF](SS1-FD-TN-001_Orbit_Contact_Coverage_Analysis.pdf)) | Orbit design, station passes, eclipses, effect of clouds on coverage |
| [Power budget](SS1-Power-Budget.md) | Energy per mode, battery thresholds |
| [Telemetry and telecommand list](SS1-TMTC-List.md) | Parameters, commands, events, packets |
| [Simulator guide](simulator/README.md) | How the simulator works, design decisions, verification log, bugs found |
| [Yamcs guide](yamcs/README.md) | Mission control configuration and mission database |

The telecommand list describes the whole mission. Only part of it is implemented so far; the simulator guide says which part.

## Repository layout

| Path | Content |
| --- | --- |
| `simulator/` | The spacecraft: onboard software, physics models, packet code, test scripts |
| `yamcs/` | The ground: Yamcs configuration and XTCE mission database |
| `spacesicily_passes.py` | Orbit, passes, eclipses and coverage of Sicily |
| `passes.csv`, `sicily_coast.csv` | Predicted station passes, and the coastline used for coverage |
| `SS1-*` | Mission documents |

## Run it

You need Python 3.12 or later and Java 21 or later. Maven is downloaded automatically.

**1. Install the Python packages and download the ephemeris** (about 17 MB, once), from the repository's main folder:

```
pip install numpy matplotlib skyfield sgp4 tzdata
python -c "from skyfield.api import load; load('de421.bsp')"
```

**2. Start Yamcs** in a first terminal:

```
cd yamcs
./mvnw yamcs:run
```

On Windows PowerShell, use `.\mvnw.cmd yamcs:run`. When it has started, open http://localhost:8090.

**3. Start the spacecraft** in a second terminal:

```
cd simulator
python main.py --speed 60
```

At this speed, one simulated minute passes every second. Telemetry appears in Yamcs, and you can send `TC_PING` or `TC_SET_MODE`. The [simulator guide](simulator/README.md) explains the other options, including how to make the solar array fail.

## Who wrote what

The project is AI-assisted. Andrea Cravana made the design decisions, wrote the physics models and the onboard software, and extended the mission database. Claude (Anthropic) drafted the documents with him, wrote the packet code, the UDP link, the main loop, the database skeleton and part of the orbit script, reviewed the code and supplied some snippets. The simulator guide lists the author of each file.

## License

[MIT](LICENSE), copyright 2026 Andrea Cravana. It covers the original work in this repository, not the third-party files described in the [Yamcs guide](yamcs/README.md#origin-and-license).
