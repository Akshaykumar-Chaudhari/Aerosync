from app.agents.llm import get_llm
from app.agents.vectorstore import retrieve_context

SYSTEM_PROMPT = """You are the Decision Support Agent inside Aerosync — the final synthesis
step. You receive the Maintenance, Scheduling and (if available) Resource agents'
outputs and must produce: (1) a clear go/no-go recommendation, (2) the regulatory
position in plain language, (3) the financial exposure figure you were given, and
(4) whether this case can close at the operations level or must escalate to
compliance/legal. Be concise and decisive: 5-7 short lines."""

# UK261/EU261 compensation bands by distance (see data_sources/regulations.py)
COMPENSATION_BANDS_GBP = {"short": 220, "medium": 350, "long": 520}


def run(state: dict) -> dict:
    flight = state["flight"]
    final_delay = state.get("final_delay_minutes", flight["delay_minutes"])
    escalation_required = state.get("escalation_required", False)

    band = flight.get("distance_band", "medium")
    per_pax = COMPENSATION_BANDS_GBP.get(band, 350)
    exposure_avoided = None
    if final_delay is not None and final_delay < 180:
        exposure_avoided = per_pax * flight.get("passenger_count", 0)

    context = retrieve_context("compensation exposure escalation operations level", k=2)
    context_text = "\n".join(f"- {c['title']}: {c['text']}" for c in context)

    prompt = f"""Maintenance:
{state.get('maintenance_output', '(not run — see escalation note)')}

Scheduling:
{state.get('scheduling_output', '')}

Resource:
{state.get('resource_output', '(skipped — no recovery option to resource-check)')}

Computed facts: projected final delay = {final_delay} minutes. Escalation flagged by Scheduling: {escalation_required}.
Estimated regulatory exposure avoided if under 3h: {'£' + str(exposure_avoided) if exposure_avoided is not None else 'not applicable'} 
({flight.get('passenger_count', 0)} passengers x £{per_pax} distance band).

Relevant reference material:
{context_text}

Produce your final decision-support summary."""

    response = get_llm().invoke([("system", SYSTEM_PROMPT), ("human", prompt)])
    output = getattr(response, "content", str(response))

    return {
        "decision_output": output,
        "regulatory_exposure_avoided_gbp": exposure_avoided,
        "retrieved": {**state.get("retrieved", {}), "decision": context},
    }
