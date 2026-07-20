from app.agents.llm import get_llm
from app.agents.vectorstore import retrieve_context
from app.agents.recovery_options import find_best_recovery_option

SYSTEM_PROMPT = """You are the Scheduling Agent inside Aerosync. You receive the Maintenance
Agent's assessment and must decide how to keep the flight's total delay from
crossing the 3-hour regulatory compensation threshold wherever operationally
possible. You are given a candidate recovery option (if one exists) that has
already been checked for feasibility by another system — it may be an aircraft
swap OR an in-place repair, whichever resolves faster; your job is to reason
about whether and how to use it and to explain the regulatory stakes, not to
invent aircraft, engineers or parts yourself. If no recovery option exists, say
so plainly and recommend escalation. Be concise: 4-6 short lines."""


def run(state: dict) -> dict:
    flight = state["flight"]
    maintenance_output = state.get("maintenance_output", "")

    recovery = find_best_recovery_option(flight, state.get("resource_data", {}))
    context = retrieve_context(
        "compensation threshold three hours extraordinary circumstances", k=2
    )
    context_text = "\n".join(f"- {c['title']}: {c['text']}" for c in context)

    if recovery:
        recovery_text = (
            f"Candidate recovery option ({recovery['type']}): {recovery['description']}. "
            f"Projected total delay if used: {recovery['projected_delay_minutes']} minutes."
        )
    else:
        recovery_text = (
            "No recovery option exists — no spare aircraft for this route/aircraft type, "
            "and no qualified engineer or in-stock part for the reported fault at this "
            "airport. The flight will ride out the unmanaged timeline."
        )

    prompt = f"""Maintenance Agent assessment:
{maintenance_output}

{recovery_text}

Relevant regulatory material:
{context_text}

Flight currently at {flight['delay_minutes']} minutes delay. Produce your scheduling decision and reasoning."""

    response = get_llm().invoke([("system", SYSTEM_PROMPT), ("human", prompt)])
    output = getattr(response, "content", str(response))

    escalation_required = recovery is None
    final_delay = (
        recovery["projected_delay_minutes"] if recovery else flight["delay_minutes"] + 130
    )

    return {
        "scheduling_output": output,
        "recovery_option": recovery,
        "escalation_required": escalation_required,
        "final_delay_minutes": final_delay,
        "retrieved": {**state.get("retrieved", {}), "scheduling": context},
    }
