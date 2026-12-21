# Runbook: MME Attach Success Rate Degradation (MME-001)

## Symptoms
Attach success rate below 95% sustained for 10 minutes; subscriber complaints of data session failure in a region.

## First checks (Packet Core L2)
1. MME CPU and active session count vs capacity threshold.
2. S1-MME SCTP association state for affected eNodeBs.
3. HSS/HLR authentication response time (rule out HLR-001 as cause).
4. Recent changes: software, configuration, traffic reroutes.

## Decision points
- CPU above 90% with rising sessions: traffic surge/overload. Engage Packet Core L3 for load balancing or capacity action.
- SCTP associations down for a cluster: treat as transport incident (MME-002), engage Transport, consider P1.
- HLR latency high: hand over to Core Signalling L2 with evidence.

## Escalation
P2 by default. Escalate to P1 bridge if attach success below 90% for 15 minutes or multiple regions affected. Owning team: Packet Core L2; escalation: Packet Core L3 / Vendor TAC.
