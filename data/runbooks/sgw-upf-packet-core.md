# Runbook: SGW / UPF Packet-Core Failures (SGW-001, SGW-002, UPF-002)

## Symptoms
SGW-001 bearer creation failure spike: bearer creation failures above 2% for 10 minutes.
SGW-002 SGW-PGW path failure: GTP path down between SGW and PGW, sessions failing.
UPF-002 UPF node unreachable: UPF node not responding to management or user-plane traffic.
PDU session failures and data session drops rise in the affected service area.

## Impact
SGW-PGW path failure and UPF unreachable are P1: data service is down for the area.
Bearer creation failure blocks new sessions while existing bearers may survive.
Rerouting sessions to healthy nodes limits impact if pool capacity allows.

## First checks (Packet Core L2 / 5G Core L2 + Transport)
1. Check SGW session load and S5/S8 link status (SGW-001 first action).
2. Verify GTP path and transport between SGW and PGW (SGW-002 first action).
3. Check UPF node health and management reachability (UPF-002 first action).
4. Confirm whether one SGW/UPF node, one path, or the whole pool is affected.
5. Check transport between nodes and recent fibre/maintenance work.

## Decision points
- If SGW session load above 85% with bearer failures: SGW resource exhaustion; engage Packet Core L3 for load balancing.
- If S5/S8 link down but transport clean: interface/GTP fault; engage Packet Core L3 with path evidence.
- If transport between SGW and PGW is down: shared transport incident; engage Transport and NOC Manager, do not restart nodes.
- If UPF management unreachable but transport clean: node failure; engage 5G Core L3 / Vendor TAC.
- If healthy pool nodes have capacity: reroute sessions to healthy SGW/UPF nodes where supported.

## Escalation
SGW-001 is P2; SGW-002 and UPF-002 are P1 by default.
SGW owning team Packet Core L2, escalate Packet Core L3; SGW-002 escalates to NOC Manager.
UPF-002 owning team 5G Core L2 + Transport, escalate 5G Core L3 / Vendor TAC.
Open the P1 bridge immediately for SGW-002/UPF-002 and update every 30 minutes.

## Closure criteria
Bearer creation success at or above 99% and GTP path stable for 30 minutes.
UPF node reachable, sessions rebalanced, no SGW/UPF alarms active.
Record path state, node health and rerouted session counts in the work log.
