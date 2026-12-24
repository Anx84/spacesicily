# SpaceSicily-1 mission control

This folder configures [Yamcs](https://yamcs.org) 5.13.7 as the mission control system of SpaceSicily-1. It receives telemetry from the [simulator](../simulator/README.md), decodes it with the mission database, checks limits, raises alarms, shows events and sends telecommands.

## Run

You need Java 21 or later. Maven is downloaded automatically.

```
./mvnw yamcs:run
```

On Windows PowerShell, use `.\mvnw.cmd yamcs:run`. Then open http://localhost:8090, select the `ss1` instance and start the simulator.

Until the first telemetry packet arrives, Yamcs shows a date in 1970. After that, its clock follows the simulated time.

Every simulator run starts at the same simulated date. To begin with an empty archive, stop Yamcs and run `./mvnw clean`, which also deletes the recorded data.

## Files

All paths are under `src/main/yamcs/`.

| File | Content |
| --- | --- |
| `mdb/xtce.xml` | Mission database: packets, parameters, limits and telecommands |
| `etc/yamcs.yaml` | Server settings: web port, data folder, instance |
| `etc/yamcs.ss1.yaml` | The `ss1` instance: data links, packet checks, time, archive services |
| `etc/processor.yaml` | Real-time processing, alarms and replays |
| `etc/ss1-events.yaml` | Text shown for each onboard event |

## Links with the spacecraft

| Link | Direction | UDP port | Handling |
| --- | --- | --- | --- |
| `udp-in` | Telemetry, spacecraft to ground | 10015 | Checks the CRC and reads the onboard time (CUC, epoch 1 January 2026) |
| `udp-out` | Telecommands, ground to spacecraft | 10025 | Sets the length and sequence count, and adds the CRC |

## Mission database

- **Telemetry:** the six housekeeping packets (`HK_EPS`, `HK_ADCS`, `HK_CDHS`, `HK_COMMS`, `HK_PAYLOAD`, `HK_THERMAL`), command verification reports, the ping reply and event reports.
- **Telecommands:** `TC_PING` and `TC_SET_MODE`.

The full plan for both is in the [telemetry and telecommand list](../SS1-TMTC-List.md).

## Local use only

This setup has no user accounts, accepts connections from any computer on the same network, and uses the template's default `secretKey`. That is fine for a simulator on a private network. Do not expose it to the internet as it is.

## Origin and license

This folder started from the [Yamcs quickstart](https://github.com/yamcs/quickstart), a template by the Yamcs project. The mission database, the event texts and the SpaceSicily-1 link and time settings were written for this project. The Maven wrapper (`mvnw`, `mvnw.cmd`) comes from the Apache Maven project under the Apache License 2.0.

The repository's MIT license covers only the parts written for SpaceSicily-1.
