# Evaluation

Run: `PYTHONPATH=src python3 -m aiops.evaluate` → `docs/evaluation-results.json`
(includes full per-scenario JSON). Method honesty: queries use alarm
domains/names only (no codes, no root cause); triage scored against golden
answers it never reads.

## Headline numbers
- Retrieval top-1 (30 golden): BM25 **30/30**, embeddings (TF-IDF+SVD)
  **30/30**, hybrid **30/30** (after expanding 11 runbooks to full depth,
  401 lines; previously 29/27/29)
- Triage team accuracy **30/30**, severity **29/30**
- Hard/ambiguous abstention **8/8**; nonsense
  query abstains ✔; single alert abstains on root cause ✔
- Tests: 16 unittest cases passing

## Hard scenarios (abstention behaviour)
| ID | Scenario | Expected | Actual | OK |
|---|---|---|---|---|
| HARD-01 | Single generic CPU alarm, no corroboration | abstain | abstain | ✔ |
| HARD-02 | Conflicting domains, no shared cause evident | abstain | abstain | ✔ |
| HARD-03 | Two P2s, different teams, ambiguous lead | abstain | abstain | ✔ |
| HARD-04 | Auth failures alone, HLR vs signalling unclear | abstain | abstain | ✔ |
| HARD-05 | Clear transport storm (control, should NOT abstain) | confident | confident | ✔ |
| HARD-06 | Security anomaly plus auth spike | abstain | abstain | ✔ |
| HARD-07 | DNS plus IMS (known cascade, should NOT abstain) | confident | confident | ✔ |
| HARD-08 | Unrelated P3 noise only | abstain | abstain | ✔ |

## Per-scenario triage (30 golden)
| ID | Alarms | Team | OK | Severity | OK | Confidence |
|---|---|---|---|---|---|---|
| SCN-01 | MME-001, GEN-001, HLR-001 | Packet Core L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-02 | MME-002, MSC-001, GEN-002 | Transport + Packet Core L2 | ✔ | P1 | ✔ | high |
| SCN-03 | PGW-001, PGW-002 | Packet Core L2 | ✔ | P2 | ✔ | medium |
| SCN-04 | IMS-001, IMS-002, GEN-001 | IMS L2 | ✔ | P2 | ✔ | high |
| SCN-05 | HLR-001 | Core Signalling L2 | ✔ | P2 | ✘ | low (abstain on root cause) |
| SCN-06 | SGW-001, GEN-001, PGW-002 | Packet Core L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-07 | SGW-002, PGW-001, GEN-002 | Transport + Packet Core L2 | ✔ | P1 | ✔ | high |
| SCN-08 | AMF-001, GEN-001, HSS-001 | 5G Core L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-09 | AMF-002, RAN-001, GEN-002 | Transport + 5G Core L2 | ✔ | P1 | ✔ | high |
| SCN-10 | SMF-001, UPF-001 | 5G Core L2 | ✔ | P2 | ✔ | medium |
| SCN-11 | UPF-001, GEN-001, GEN-002 | 5G Core L2 | ✔ | P2 | ✔ | high |
| SCN-12 | UPF-002, SMF-001, AMF-001 | 5G Core L2 + Transport | ✔ | P1 | ✔ | high |
| SCN-13 | HSS-001, IMS-002, HLR-001 | Core Signalling L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-14 | DNS-001, IMS-001, PGW-001 | Platform L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-15 | NTP-001, HSS-001 | Core Signalling L2 | ✔ | P2 | ✔ | medium |
| SCN-16 | DB-001, HLR-002, HSS-001 | Database L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-17 | CHG-001, PGW-002 | Charging L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-18 | SEC-001, HLR-001 | Security Operations | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-19 | PWR-001, RAN-001, MME-002 | RAN + Transport L2 | ✔ | P1 | ✔ | high |
| SCN-20 | MSC-001, GEN-002 | Voice Core L2 | ✔ | P2 | ✔ | medium |
| SCN-21 | MSC-002, HLR-001 | Core Signalling L2 | ✔ | P2 | ✔ | medium |
| SCN-22 | IMS-002, HSS-001 | IMS L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-23 | PGW-002, CHG-001 | Packet Core L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-24 | MME-002, RAN-001 | Transport + Packet Core L2 | ✔ | P1 | ✔ | medium |
| SCN-25 | GEN-001 | NOC L1 | ✔ | P3 | ✔ | low (abstain on root cause) |
| SCN-26 | RAN-001, MME-002, MSC-001, GEN-002, PWR-001 | RAN + Transport L2 | ✔ | P1 | ✔ | high |
| SCN-27 | AMF-001, HSS-001, DB-001 | 5G Core L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-28 | PGW-001, SGW-001 | Packet Core L2 | ✔ | P2 | ✔ | medium |
| SCN-29 | IMS-001, DNS-001, GEN-001 | IMS L2 | ✔ | P2 | ✔ | low (abstain on root cause) |
| SCN-30 | HLR-002, DB-001 | Database L2 | ✔ | P2 | ✔ | medium |

## Caveats (honest)
Synthetic set is easy; numbers are a floor, not production claims. Next:
neural embeddings (nomic-embed-text) comparison, LLM explanation
faithfulness scoring, time-saved simulation.
