# Runbook: Subscriber Data and Database (HLR-002, DB-001)
## Symptoms
Subscriber data inconsistency, authentication failures for a subset of IMSIs, replication lag growth.
## First checks
Compare HLR vs provisioning records for sample IMSIs, replication lag trend, database load, recent provisioning batches.
## Escalation
Owning team Provisioning + Core L2, Database L2 for replication. Escalate Database L3 / IT Provisioning lead. Abstain on root cause until sample-IMSI comparison is done.
