from app.agents.llm import get_llm
from app.agents.vectorstore import retrieve_context

SYSTEM_PROMPT = """You are the Maintenance Agent inside Aerosync, an airline operations-control
assistant. You reason like an aircraft maintenance engineer: assess whether a
reported fault could be dispatched under a Minimum Equipment List (MEL) provision,
what verification is needed before sign-off, and a realistic time range for that
verification. Do not invent a specific MEL reference number if none was supplied —
reason about MEL dispatch conditions generally instead. Be concise: 4-6 short lines."""


def run(state: dict) -> dict:
    flight = state["flight"]
    fault = flight.get("fault_description") or "no fault reported — delay is from another cause"

    context = retrieve_context(f"MEL dispatch conditions for fault: {fault}", k=2)
    context_text = "\n".join(f"- {c['title']}: {c['text']}" for c in context)

    prompt = f"""Flight {flight['flight_number']} ({flight['origin_iata']} -> {flight['destination_iata']}),
aircraft {flight['aircraft_type']} tail {flight['tail_number']}.
Reported fault: {fault}
Elapsed delay so far: {flight['delay_minutes']} minutes.

Relevant reference material:
{context_text}

Produce your maintenance assessment."""

    response = get_llm().invoke([("system", SYSTEM_PROMPT), ("human", prompt)])
    output = getattr(response, "content", str(response))

    return {
        "maintenance_output": output,
        "retrieved": {**state.get("retrieved", {}), "maintenance": context},
    }
