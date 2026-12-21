"""Grounded explanation layer: cited triage narrative.

Why an interface + fallback: the capstone design calls for a local LLM
(Ollama, e.g. phi3) explaining the triage with runbook citations. Ollama is
not installed in every environment (including this VM), so:
- if OLLAMA_HOST is set and reachable, we call it with ONLY the triage facts
  + retrieved runbook sections, and require citations in the prompt;
- otherwise we produce a deterministic template explanation from the same
  facts, clearly labelled "template (no LLM)".
We never fake LLM output. Removing this module loses the narrative; the
deterministic ticket (team/action) is unaffected by design.
"""
import json
import os
import urllib.request


def explain(triage_result: dict, citations: list[dict], alarm_names: list[str]) -> dict:
    host = os.environ.get("OLLAMA_HOST", "").rstrip("/")
    if host:
        try:
            return {"source": "ollama", "text": _ollama(host, triage_result, citations, alarm_names)}
        except Exception as exc:  # fall back, but say why
            return {"source": f"template (Ollama unreachable: {exc.__class__.__name__})",
                    "text": _template(triage_result, citations, alarm_names)}
    return {"source": "template (no LLM configured)",
            "text": _template(triage_result, citations, alarm_names)}


def _template(t: dict, citations: list[dict], alarm_names: list[str]) -> str:
    cites = "; ".join(f"[{i+1}] {c['source']}#{c['section']}"
                      for i, c in enumerate(citations)) or "none - abstained"
    return (
        f"{t['severity']} incident from {len(alarm_names)} alarm(s): "
        f"{', '.join(alarm_names)}. {t['probable_cause']}. "
        f"Engage {t['owning_team']}; first action: {t['first_action']}. "
        f"{t['escalation']}. Confidence: {t['confidence']}. Sources: {cites}."
    )


def _ollama(host: str, t: dict, citations: list[dict], alarm_names: list[str]) -> str:
    evidence = "\n\n".join(f"[{i+1}] {c['source']}#{c['section']}\n{c['text'][:800]}"
                           for i, c in enumerate(citations))
    prompt = (
        "You are a telecom NOC assistant. Explain this triage in <=120 words. "
        "Use ONLY the facts and evidence below. Cite evidence as [1], [2]. "
        "Do not invent teams, actions or causes.\n"
        f"Alarms: {alarm_names}\nTriage: {json.dumps(t)}\nEvidence:\n{evidence}"
    )
    body = json.dumps({"model": os.environ.get("OLLAMA_MODEL", "phi3"),
                       "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(host + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["response"].strip()
