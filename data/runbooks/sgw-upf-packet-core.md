# Runbook: SGW / UPF Packet-Core Failures (SGW-001, SGW-002, UPF-002)
## Symptoms
Bearer creation failure spike, SGW-PGW GTP path failure, UPF node unreachable, PDU session failures.
## First checks
SGW session load, S5/S8 link status, GTP path between SGW and PGW, UPF node health and management reachability, transport between nodes.
## Escalation
Owning team Packet Core L2 (5G Core L2 for UPF). SGW-PGW path failure and UPF unreachable are P1: engage Transport and NOC Manager, reroute sessions to healthy nodes where supported.
