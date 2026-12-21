# Runbook: MSC Voice KPI Degradation (MSC-001, MSC-002)

## Symptoms
MSC-001 call setup success rate drop: call setup success below 95% for 10 minutes.
MSC-002 location update failure spike: location update failures above 2% for 10 minutes.
Subscribers report call failure, unreachable called party, or delayed paging.

## Impact
Circuit-switched voice and CS fallback degrade; emergency-call routing must be watched.
Location update failure makes subscribers unreachable even where radio coverage is fine.
Trunk congestion at busy hour can turn a P3 location issue into a voice outage.

## First checks (Voice Core L2)
1. Check trunk utilisation and signalling link status (MSC-001 first action).
2. Check VLR occupancy and MAP response times (MSC-002 first action).
3. Check BICC/ISUP link state per route; identify congested or failed trunk groups.
4. Confirm whether one MSC, one route, or the whole pool is affected.
5. Review recent changes: trunk config, routing tables, interconnect work.

## Decision points
- If trunk utilisation above 90% on one route: trunk congestion; reroute via alternate MSC/route, engage Voice Core L3.
- If BICC/ISUP links down to one interconnect: engage Transport and the interconnect partner with link evidence.
- If VLR occupancy above 90%: VLR capacity issue; engage Voice Core L3 for capacity action.
- If MAP response to HLR is slow: HLR latency (HLR-001); hand evidence to Core Signalling L3.
- If MSC CPU above 85% with call attempts rising: MSC overload; shed non-essential traffic per Voice Core L3 guidance.

## Escalation
MSC-001 is P2 and MSC-002 is P3 by default. Owning team: Voice Core L2.
Escalate Voice Core L3 if call setup success below 90% for 15 minutes.
Escalate Core Signalling L3 when MAP/HLR latency is the proven cause.
Open a P1 bridge if voice call setup is near-zero across a region.

## Closure criteria
Call setup success at or above 98% and location update failures below 0.5% for 30 minutes.
Trunk utilisation and VLR occupancy back within normal bands; no MSC alarms active.
Record route/trunk state, VLR occupancy and MAP latency in the ticket work log.
