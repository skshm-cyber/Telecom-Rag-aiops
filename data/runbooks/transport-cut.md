# Runbook: Transport Cut / Link Down Cluster (MME-002, AMF-002, RAN-001)

## Symptoms
MME-002 S1-MME link down: SCTP associations lost for an eNodeB cluster.
AMF-002 N2 link down to gNodeB cluster: N2 SCTP associations lost for a gNodeB cluster.
RAN-001 eNodeB/gNodeB outage cluster: multiple sites down in one geography.
Call and data KPIs drop together; do not chase individual node alarms.

## Impact
Shared transport failure takes down voice and data for the whole cluster at once.
Root cause is shared transport or aggregation-site power, not each node separately.
Restoration depends on fibre/power field work, so early dispatch decides outage length.

## First checks (Transport + Packet/5G Core L2 / RAN + Transport L2)
1. Verify transport path and SCTP association state (MME-002/AMF-002 first action).
2. Confirm site power and transport status at the aggregation site (RAN-001).
3. Check site power alarm PWR-001 and DG status for the aggregation site.
4. Check recent fibre work, road work, or planned maintenance on the route.
5. Map affected eNodeB/gNodeB cluster to one aggregation path before dispatching.

## Decision points
- If aggregation transport path down and power clean: fibre cut likely; dispatch field team for fibre restoration.
- If aggregation site on battery/DG not started: power failure; engage Field Operations, protect battery time.
- If only one eNodeB/gNodeB down: not a cluster cut; hand to RAN team as single-site fault.
- If SCTP down but transport ping clean: SCTP association issue; engage Packet/5G Core L2, not fibre team.
- If a protection path exists: switch traffic to protection path first, repair working path after.

## Escalation
P1 by default for MME-002, AMF-002 and RAN-001. Open the bridge immediately.
MME-002: Transport + Packet Core L2, escalate NOC Manager / Transport L3.
AMF-002: Transport + 5G Core L2, escalate NOC Manager.
RAN-001: RAN + Transport L2, escalate NOC Manager; update bridge every 30 minutes.

## Closure criteria
Transport path restored, SCTP associations re-established, cluster KPIs at baseline for 30 minutes.
All eNodeB/gNodeB in the cluster back on air; site power stable.
Record cut location/power findings, protection switching and restoration time in the work log.
