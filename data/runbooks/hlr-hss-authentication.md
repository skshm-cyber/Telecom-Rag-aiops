# Runbook: HLR/HSS Authentication Failures (HLR-001, HSS-001)

## Symptoms
HLR-001 authentication failure spike: authentication failures above 2% for 10 minutes.
HSS-001 Diameter Cx/S6a timeout spike: Cx/S6a timeouts above 2% for 10 minutes.
Attach, registration and VoLTE failures rise across MME, AMF and IMS together.
Subscribers report no service or repeated registration failure in multiple areas.

## Impact
Authentication is on the path for attach, location update and IMS registration.
A slow HLR/HSS therefore looks like many domain failures at once (MME-001, IMS-002).
If evidence is ambiguous, abstain on root cause and request latency data first.

## First checks (Core Signalling L2)
1. Check HLR DB response time and MAP link utilisation (HLR-001 first action).
2. Check Diameter peer status and HSS DB response (HSS-001 first action).
3. Check replication lag (DB-001) and AuC synchronisation state.
4. Confirm whether one HLR/HSS node, one peer, or the whole pool is slow.
5. Review recent changes: provisioning batches, DB maintenance, peer config.

## Decision points
- If HLR/HSS DB response above 500 ms sustained: database latency; engage Core Signalling L3 and Database L3.
- If MAP/Diameter link utilisation above 85%: signalling congestion; check top talkers and peer queues.
- If only Cx timeouts with S6a clean: IMS-facing peer issue; engage IMS L2 with peer evidence.
- If only a subset of IMSIs fail: suspect subscriber data inconsistency (HLR-002), not platform failure.
- If DB and peers are clean: hand back to MME/IMS teams; HLR/HSS is not the cause.

## Escalation
P2 by default for HLR-001 and HSS-001. Owning team: Core Signalling L2.
Escalate Core Signalling L3 if failures above 5% for 15 minutes; Database L3 for DB latency.
Open a P1 bridge if authentication is near-zero across regions.

## Closure criteria
Authentication success at or above 99% and Cx/S6a timeouts below 0.5% for 30 minutes.
DB response and peer utilisation back within normal bands; no HLR/HSS alarms active.
Record DB latency, peer state and affected domains in the ticket work log.
