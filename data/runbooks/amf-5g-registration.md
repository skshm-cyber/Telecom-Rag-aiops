# Runbook: 5G Registration Degradation (AMF-001, SMF-001, UPF-001)

## Symptoms
AMF-001 5G registration success degradation: registration success below 95% for 10 minutes.
SMF-001 PDU session establishment failure: PDU session success below 95% for 10 minutes.
UPF-001 user plane throughput degradation: throughput down 30% vs same-hour baseline.
Subscribers report 5G attach failure, data session failure, or very slow data in one region.

## Impact
New 5G registrations and PDU sessions fail; existing sessions may survive on UPF.
VoNR and data services degrade for the affected AMF/SMF/UPF service area.
Impact grows quickly at busy hour if AMF overload sheds registration attempts.

## First checks (5G Core L2)
1. Check AMF load, N2 links and UDM response time (AMF-001 first action).
2. Check SMF load and UPF availability/selection for failed PDU sessions (SMF-001).
3. Check UPF CPU and N3/N6 interface utilisation (UPF-001).
4. Confirm whether one AMF/SMF/UPF node or the whole pool is affected.
5. Review recent changes: software, configuration, policy, traffic reroutes.

## Decision points
- If AMF CPU above 85% with rising registrations: AMF overload; engage 5G Core L3 for load balancing.
- If N2 SCTP associations down for a gNodeB cluster: treat as AMF-002 transport incident, engage Transport + 5G Core L2.
- If UDM latency high: registration failure is downstream; hand evidence to Core Signalling L2.
- If SMF cannot select a UPF: check UPF availability and policy errors before restarting SMF.
- If UPF CPU saturated but N3/N6 links clean: UPF congestion; move sessions to a healthy UPF where supported.

## Escalation
P2 by default for AMF-001, SMF-001 and UPF-001. Owning team: 5G Core L2.
Escalate to 5G Core L3 if success below 90% for 15 minutes or multiple regions affected.
Open a P1 bridge with NOC Manager if registration is near-zero across a region.

## Closure criteria
Registration and PDU session success at or above 98% for 30 minutes.
UPF throughput back within 10% of baseline; no AMF/SMF/UPF alarms active.
Record root cause, affected region and session counts in the ticket work log.
