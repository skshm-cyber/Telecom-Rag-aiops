# Runbook: PGW Session/Bearer Failure (PGW-001, PGW-002)

## Symptoms
PGW-001 GTP tunnel creation failure: tunnel creation failures above 2% for 10 minutes.
PGW-002 data session drop spike: session drops double the same-hour baseline.
APN-specific complaints: one APN fails while others work on the same PGW.

## Impact
Subscribers attach but cannot get data sessions, or sessions drop mid-use.
IP pool depletion affects new sessions first; existing sessions keep their addresses.
Charging interface failure (Gx/Gy) can drop sessions even when the PGW is healthy.

## First checks (Packet Core L2)
1. Check IP pool utilisation and APN configuration (PGW-001 first action).
2. Check PGW node health and Gx/Gy interface status (PGW-002 first action).
3. Confirm whether one PGW, one APN, or the whole pool is affected.
4. Check recent APN configuration changes and IP pool extensions.
5. Check SGW-PGW path health (SGW-002) before blaming the PGW node.

## Decision points
- If IP pool utilisation above 90% for the failing APN: pool depletion; extend pool or shift APN traffic, engage Packet Core L3.
- If APN config changed in the last 4 hours: roll back or correct config first, then re-measure.
- If Gx/Gy errors rise with session drops: charging interface failure; engage Charging team with peer evidence.
- If PGW node restarted recently: expect a session re-establishment storm; monitor, do not restart again.
- If all APNs on one PGW fail and node health is bad: drain the PGW and engage Packet Core L3.

## Escalation
P2 by default for PGW-001 and PGW-002. Owning team: Packet Core L2.
Escalate Packet Core L3 if pool cannot be extended or node fault is suspected.
Escalate Packet Core L3 / Charging team when Gx/Gy or OCS is implicated.
Open a P1 bridge if data sessions are near-zero across a region.

## Closure criteria
GTP tunnel creation success at or above 99% and session drops at baseline for 30 minutes.
IP pool utilisation below 80% per APN; Gx/Gy error rate normal; no PGW alarms active.
Record pool utilisation, APN findings and Gx/Gy state in the ticket work log.
