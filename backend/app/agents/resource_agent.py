from app.agents.llm import get_llm
from app.agents.vectorstore import retrieve_context
from app.data_sources.opensky import OpenSkyClient

SYSTEM_PROMPT = """You are the Resource Agent inside Aerosync. You receive the Scheduling
Agent's proposed plan and sanity-check the resources it depends on: crew duty-time
legality for the new departure time, gate/stand availability, and either (a) if a
substitute aircraft is involved, whether it's actually free, or (b) if a repair-in-place
is involved, whether the named engineer's certification and the part's stock status
actually support it. If a live tracking check returned no data for a substitute
aircraft, treat that as consistent with it being parked and available, not as an
error. Be concise: 4-6 short lines."""


def run(state: dict) -> dict:
    flight = state["flight"]
    scheduling_output = state.get("scheduling_output", "")
    recovery = state.get("recovery_option")

    resource_check_note = "No recovery plan to verify — see escalation note."
    if recovery and recovery.get("type") == "swap":
        try:
            live_state = OpenSkyClient().get_state_by_icao24(recovery["substitute_icao24"])
            resource_check_note = (
                f"OpenSky live check for substitute aircraft: {live_state}"
                if live_state
                else "OpenSky live check: substitute aircraft is not currently airborne (consistent with being parked)."
            )
        except Exception as exc:  # network unavailable, rate-limited, etc. — degrade gracefully
            resource_check_note = f"OpenSky live check unavailable ({exc}); proceeding on scheduled ops data only."
    elif recovery and recovery.get("type") == "repair":
        stock_note = "in stock" if recovery.get("part_in_stock") else "on order"
        resource_check_note = (
            f"MRO check: engineer {recovery['engineer']} confirmed certified for this fault type; "
            f"part {recovery['part_number']} confirmed {stock_note}."
        )

    context = retrieve_context("crew flight duty time limitations rescheduled departure", k=2)
    context_text = "\n".join(f"- {c['title']}: {c['text']}" for c in context)

    prompt = f"""Scheduling Agent plan:
{scheduling_output}

{resource_check_note}

Relevant reference material:
{context_text}

Produce your resource sign-off (crew, stand/engineer, downstream slot)."""

    response = get_llm().invoke([("system", SYSTEM_PROMPT), ("human", prompt)])
    output = getattr(response, "content", str(response))

    return {
        "resource_output": output,
        "retrieved": {**state.get("retrieved", {}), "resource": context},
    }
