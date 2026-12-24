# SS1 Project Roadmap

SpaceSicily-1 portfolio project, status on 23 December 2026. Live version: the "SpaceSicily-1 Project Roadmap" whiteboard.

Design and analysis are finished (ConOps, flight dynamics TN-001, power budget, TM/TC list Issue 1.0). The simulator is about three-quarters done and about a week ahead of plan. The week 1 milestone (TC/TM loop with Yamcs) was reached on 15 December. Since then all physics models (orbit and eclipse, battery, thermal with heater thermostat, payload, communications, attitude, onboard computer) have been built and each verified against the mission's own analyses; all six housekeeping packets are decoded in Yamcs with units, limits and alarms; the mode manager executes and refuses mode changes with PUS 1 reports; and the onboard software protects the battery by itself (payload cut at 80 %, SAFE at 70 %, PUS 5 events shown on the Yamcs Events page, command constraints), demonstrated end to end with an injected solar array failure. Yamcs mission time now follows the simulator time. Next: contact windows (link only during Sicily passes), PUS 15 packet stores (record out of contact, dump in pass), PUS 11 time-tagged commands.

Expected project finish: 25–28 January 2027.

| # | Phase | Status | Dates | Output |
| --- | --- | --- | --- | --- |
| 1 | Yamcs environment and overview display | Done | 6–8 Nov 2026 | Yamcs, Yamcs Studio, ESA-style overview display |
| 2 | Concept of Operations | Done | 8 Nov 2026 | SS1-ConOps |
| 3 | Flight dynamics | Done | 8 Nov – 8 Dec 2026 | SS1-FD-TN-001 |
| 4 | Power budget | Done (unit values to verify) | 8 Dec 2026 | SS1-Power-Budget |
| 5 | TM/TC list | Done: Issue 1.0 baselined | 8–12 Dec 2026 | SS1-TMTC-List |
| 6 | Simulator | In progress, about 75 % (TC/TM loop; all physics models; 6 of 6 HK packets; mode manager; battery protection with events; solar array failure injection). Left: contact windows, PUS 15, PUS 11 | ~12 Dec 2026 – 2 Jan 2027 (about 3 weeks) | Python spacecraft with CCSDS/PUS TM/TC |
| 7 | Mission database and displays | Started, about 60 % (PUS headers, verification reports, all 6 HK packets, TC_PING, TC_SET_MODE, event reports and Yamcs event decoder, simulation time). Left: command verifiers, displays | ~2–9 Jan 2027 (about 1 week) | Yamcs MDB, operations displays |
| 8 | Flight Operations Plan | Planned | ~9–23 Jan 2027 (1–2 weeks) | 5 nominal and 3 contingency procedures |
| 9 | Simulation campaign | Planned | ~23–30 Jan 2027 (about 1 week) | Injected failures, diagnosis and recovery records |
| 10 | Portfolio packaging | Started early (git, GitHub, simulator README with verification log and FDIR scenario images) | ~30 Jan – 3 Feb 2027 | GitHub repository, README, final document set |

**Milestones:** ConOps (8 Nov) · TN-001 issued (8 Dec) · TM/TC list Issue 1.0 (12 Dec) · first TC/TM loop with Yamcs (15 Dec) · simulator demo (~2 Jan) · full operations demo (~3 Feb, expected 25–28 Jan).

**TM/TC list Issue 1.1 candidates** (found while building): command APID 99 is not in the list; TM[17,2] ping reply on APID 111 is not in the Packets tab; TC[8,1] layout and function IDs (SET_MODE = 1); acceptance failure codes 8–9 and completion failure codes 1–3; event IDs (1 SAFE entry, 2 payload off) and the event report layout.
