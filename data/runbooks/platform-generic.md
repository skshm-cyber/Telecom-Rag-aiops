# Runbook: Platform Generic Alarms (GEN-001, GEN-002, DNS-001, NTP-001, PWR-001)

## Symptoms
GEN-001 node CPU utilisation high: CPU above 85% for 15 minutes on a core/platform node.
GEN-002 link utilisation threshold breach: link above 85% utilisation for 15 minutes.
DNS-001 DNS resolution failure for core FQDNs: resolution failures above 1% for 5 minutes.
NTP-001 NTP synchronisation loss: clock drift above 500 ms or NTP source unreachable.
PWR-001 site power failure on battery: mains failure, site running on battery/DG not started.

## Impact
Platform faults cascade: DNS failure breaks IMS/PGW peer discovery (IMS-001).
Clock drift corrupts signalling timestamps and alarm correlation across domains.
Site power failure becomes a RAN/transport outage when battery exhausts (RAN-001).

## First checks (NOC L1 / Platform L2 / Transport L2 / Field Operations)
1. GEN-001: identify top processes and traffic trend (NOC L1 first action).
2. GEN-002: verify if reroute-related; check capacity headroom (Transport L2).
3. DNS-001: check DNS server health and recent zone changes (Platform L2).
4. NTP-001: check NTP source reachability and drift values (Platform L2).
5. PWR-001: dispatch field team and check DG status (Field Operations).

## Decision points
- If CPU high from one runaway process: Platform L2 to restart that process, not the whole node.
- If link utilisation follows a failure reroute: treat the original failure first; engage Capacity Planning for headroom.
- If DNS zone changed in the last 4 hours: roll back the zone change and re-test core FQDNs.
- If NTP drift is growing on multiple nodes: check the common NTP source before touching clients.
- If aggregation site is on battery with DG not started: treat as P1 risk, escalate Field Ops Manager immediately.

## Escalation
GEN-001, GEN-002 and NTP-001 are P3; DNS-001 and PWR-001 are P2 by default.
GEN-001: NOC L1 to Platform L2. GEN-002: Transport L2 to Capacity Planning.
DNS-001/NTP-001: Platform L2 to Platform L3. PWR-001: Field Operations to Field Ops Manager.
Open a P1 bridge if DNS failure or power loss is taking down core services.

## Closure criteria
CPU and link utilisation below 70%, DNS resolution success at or above 99.9% for 30 minutes.
NTP drift below 100 ms on affected nodes; mains/DG power stable at the site.
Record process/link/DNS/NTP/power findings and timestamps in the ticket work log.
