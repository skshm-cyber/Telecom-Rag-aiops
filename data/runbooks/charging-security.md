# Runbook: Charging and Signalling Security (CHG-001, SEC-001)

## Symptoms
CHG-001 online charging session failure: Gy credit-control failures above 2% for 10 minutes.
Subscribers cannot start data sessions, or sessions drop when quota renewal fails.
SEC-001 signalling firewall anomaly detected: malformed signalling rate above baseline.
Possible attack pattern: unusual source nodes, message types or destination GTs.

## Impact
Charging failure blocks or drops prepaid data sessions and risks revenue leakage.
Signalling anomaly can congest MAP/Diameter peers and affect authentication (HLR-001).
Do not block traffic without Security Lead approval; wrong blocks cut real subscribers.

## First checks (Charging L2 / Security Operations)
1. Check OCS load and Gy peer status for CHG-001 (catalogue first action).
2. Confirm whether one OCS node, one Gy peer, or all charging peers are failing.
3. For SEC-001, review flagged signalling patterns and source nodes.
4. Compare anomaly rate vs 7-day same-hour baseline; capture sample messages.
5. Check recent changes: OCS config, tariff/quota changes, firewall rule updates.

## Decision points
- If OCS CPU above 85% and Gy timeouts rising: OCS overload; engage Charging L3.
- If one Gy peer down but OCS healthy: peer/interface fault; engage Packet Core L2 with evidence.
- If anomaly from one external source with malformed messages: Security Operations to propose block to Security Lead.
- If anomaly matches a known roaming partner pattern: treat as partner misconfiguration, not attack.
- If charging and signalling alarms rise together: check shared Diameter peer congestion (HSS-001).

## Escalation
P2 by default for CHG-001 and SEC-001.
Charging: owning team Charging L2, escalate Charging L3 if failures above 5% for 15 minutes.
Security: owning team Security Operations, escalate Security Lead immediately for suspected attack.
Open a P1 bridge if prepaid data is blocked region-wide.

## Closure criteria
Gy success at or above 99% for 30 minutes; no stuck charging sessions.
Signalling anomaly rate back to baseline for 60 minutes, samples archived.
Record OCS/peer state, source analysis and any approved blocks in the work log.
