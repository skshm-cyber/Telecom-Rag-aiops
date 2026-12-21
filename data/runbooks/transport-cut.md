# Runbook: Transport Cut / Link Down Cluster (MME-002, AMF-002, RAN-001)
Symptoms: multiple eNodeB/gNodeB down in one geography, SCTP associations lost, call/data KPIs drop together.
First checks: aggregation transport path status, site power (PWR-001), recent fibre work.
Owning team: Transport + Packet/5G Core L2. Severity P1, open bridge immediately, engage NOC Manager and field team for fibre restoration. Do not chase individual node alarms - root cause is shared transport.
