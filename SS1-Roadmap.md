# SS1 Project Roadmap

SpaceSicily-1 portfolio project, status on 15 December 2026. Live version: the "SpaceSicily-1 Project Roadmap" whiteboard.

Design and analysis are finished, and the TM/TC list is baselined as Issue 1.0 after review. The simulator is slightly ahead of plan: the week 1 milestone was reached on 15 December, four days early. Yamcs sends TC_PING, the simulated spacecraft answers with PUS 1 verification reports and TM[17,2], sends HK_EPS on a phased housekeeping schedule, and Yamcs decodes it from the SpaceSicily-1 mission database with units and limits. Next: real physics (orbit, eclipse, battery, thermal) and the mode manager. Demonstrable by about 2 January. The TM/TC review took three extra days, so later dates moved by three days; they remain estimates at the current evening pace.

| # | Phase | Status | Dates | Output |
| --- | --- | --- | --- | --- |
| 1 | Yamcs environment and overview display | Done | 6–8 Nov 2026 | Yamcs, Yamcs Studio, ESA-style overview display |
| 2 | Concept of Operations | Done | 8 Nov 2026 | SS1-ConOps |
| 3 | Flight dynamics | Done | 8 Nov – 8 Dec 2026 | SS1-FD-TN-001 |
| 4 | Power budget | Done (unit values to verify) | 8 Dec 2026 | SS1-Power-Budget |
| 5 | TM/TC list | Done: Issue 1.0 baselined | 8–12 Dec 2026 | SS1-TMTC-List |
| 6 | Simulator | In progress (week 1 done 15 Dec: ping and HK_EPS end to end in Yamcs) | ~12 Dec 2026 – 2 Jan 2027 (about 3 weeks) | Python spacecraft with CCSDS/PUS TM/TC |
| 7 | Mission database and displays | Started (PUS headers, verification reports, HK_EPS, TC_PING) | ~2–9 Jan 2027 (about 1 week) | Yamcs MDB, operations displays |
| 8 | Flight Operations Plan | Planned | ~9–23 Jan 2027 (1–2 weeks) | 5 nominal and 3 contingency procedures |
| 9 | Simulation campaign | Planned | ~23–30 Jan 2027 (about 1 week) | Injected failures, diagnosis and recovery records |
| 10 | Portfolio packaging | Planned | ~30 Jan – 3 Feb 2027 | GitHub repository, README, final document set |

**Milestones:** ConOps (8 Nov) · TN-001 issued (8 Dec) · TM/TC list Issue 1.0 (12 Dec) · first TC/TM loop with Yamcs (15 Dec) · simulator demo (~2 Jan) · full operations demo (~3 Feb).

**TM/TC list Issue 1.1 candidates** (found while building): command APID 99 is not in the list; TM[17,2] ping reply on APID 111 is not in the Packets tab.
