# Runbook: IMS/VoLTE Registration Failure (IMS-001, IMS-002)

## Symptoms
IMS-001 SIP 503 response spike: SIP 503 responses above 2% of requests for 10 minutes.
IMS-002 VoLTE registration failure: VoLTE registration success below 95% for 10 minutes.
Subscribers report VoLTE not registering, calls falling back to 2G/3G, or call setup failure.

## Impact
VoLTE voice service degrades while data may still work, which confuses first reports.
Registration storms can overload P-CSCF/S-CSCF and make the failure self-sustaining.
DNS or HSS faults present as IMS failure; check dependencies before restarting CSCF nodes.

## First checks (IMS L2)
1. Check CSCF node load and DNS resolution (IMS-001 first action).
2. Check Diameter Cx interface and HSS response time (IMS-002 first action).
3. Check IMS APN health and bearer setup success with Packet Core evidence.
4. Confirm whether one P-CSCF/S-CSCF node or the whole IMS pool is affected.
5. Review recent changes: CSCF config, DNS zone changes, certificate expiry.

## Decision points
- If P-CSCF CPU above 85% with registration storm: IMS overload; engage IMS L3 for load shedding.
- If DNS resolution for core FQDNs failing: DNS-001 platform fault; engage Platform L2 first.
- If Cx timeouts with HSS latency high: HSS-001; hand evidence to Core Signalling L2.
- If IMS APN bearer failures rise with PGW alarms: engage Packet Core L3 (IMS-002 escalation path).
- If only one CSCF node returns 503: drain that node and keep service on the pool.

## Escalation
P2 by default for IMS-001 and IMS-002. Owning team: IMS L2.
Escalate IMS L3 if registration success below 90% for 15 minutes.
Escalate IMS L3 / Packet Core L3 when APN or bearer setup is implicated.
Open a P1 bridge if VoLTE registration is near-zero across a region.

## Closure criteria
VoLTE registration success at or above 98% and SIP 503 below 0.5% for 30 minutes.
Cx/HSS response and DNS resolution normal; no IMS alarms active.
Record CSCF load, Cx state and dependency findings in the ticket work log.
