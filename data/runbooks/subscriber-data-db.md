# Runbook: Subscriber Data and Database (HLR-002, DB-001)

## Symptoms
HLR-002 subscriber data inconsistency: authentication/profile failures for a subset of IMSIs.
DB-001 subscriber database replication lag: replication lag above 60 seconds and growing.
New activations or plan changes not reflecting; some subscribers work, others do not.
Abstain on root cause until sample-IMSI comparison is done.

## Impact
Affected subscribers cannot authenticate or get wrong services, while the platform looks healthy.
Replication lag spreads stale data to HLR/HSS peers and prolongs inconsistency.
Bulk provisioning errors can affect thousands of IMSIs from one batch.

## First checks (Provisioning + Core L2 / Database L2)
1. Compare HLR vs provisioning records for sample IMSIs (HLR-002 first action).
2. Check replication lag trend and DB load (DB-001 first action).
3. Identify whether failures share a provisioning batch, region, or IMSI range.
4. Check recent provisioning batches and replication link congestion.
5. Confirm whether lag is growing, stable, or recovering before intervening.

## Decision points
- If sample IMSIs differ between provisioning and HLR: provisioning error; engage IT Provisioning lead for batch correction.
- If records match but authentication still fails: hand evidence to Core Signalling L2 (HLR-001 path).
- If replication lag growing with DB load high: engage Database L3; do not restart replication blindly.
- If lag follows a bulk batch: pause further batches until lag recovers below 10 seconds.
- If only one replica lags: isolate that replica and keep reads on healthy replicas.

## Escalation
HLR-002 is P3 and DB-001 is P2 by default.
HLR-002 owning team Provisioning + Core L2, escalate IT Provisioning lead.
DB-001 owning team Database L2, escalate Database L3 if lag above 300 seconds.
Open a P1 bridge only if inconsistency blocks authentication region-wide.

## Closure criteria
Sample IMSIs match across provisioning and HLR; affected batch corrected or re-provisioned.
Replication lag below 10 seconds for 30 minutes; DB load within normal band.
Record sample-IMSI findings, batch IDs and lag trend in the ticket work log.
