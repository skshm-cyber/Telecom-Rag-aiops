# Runbook: MME Attach Success Rate Degradation (MME-001)

## Symptoms
MME-001 attach success rate degradation: attach success below 95% sustained for 10 minutes.
Subscriber complaints of data session failure in a region; attach attempts rising.
MME overload, S1 interface issue or HSS latency are the catalogue likely causes.

## Impact
New 4G attaches fail; already-attached subscribers may keep working until re-attach.
Busy-hour impact grows fast because failed devices retry and add signalling load.
VoLTE registration also suffers because IMS depends on successful attach (IMS-002).

## First checks (Packet Core L2)
1. Check MME CPU/session load and S1 link status (MME-001 first action).
2. MME CPU and active session count vs capacity threshold.
3. S1-MME SCTP association state for affected eNodeBs.
4. HSS/HLR authentication response time (rule out HLR-001 as cause).
5. Recent changes: software, configuration, traffic reroutes.

## Decision points
- CPU above 90% with rising sessions: traffic surge/overload. Engage Packet Core L3 for load balancing or capacity action.
- SCTP associations down for a cluster: treat as transport incident (MME-002), engage Transport + Packet Core L2, consider P1.
- HLR latency high: hand over to Core Signalling L2 with evidence.
- If one MME node in the pool is saturated: rebalance eNodeBs across the pool before restarting.
- If attach failures are APN-specific: check PGW session failure (PGW-001), not MME capacity.

## Escalation
P2 by default. Owning team: Packet Core L2; escalation: Packet Core L3 / Vendor TAC.
Escalate to P1 bridge if attach success below 90% for 15 minutes or multiple regions affected.
Engage NOC Manager on the P1 bridge and update every 30 minutes.

## Closure criteria
Attach success rate at or above 98% for 30 minutes; MME CPU below 70%.
S1 SCTP associations stable and no MME-001 alarm active.
Record root cause, peak CPU/session counts and affected eNodeBs in the work log.
