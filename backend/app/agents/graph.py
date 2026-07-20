from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from app.agents import maintenance_agent, scheduling_agent, resource_agent, decision_agent


class AerosyncState(TypedDict, total=False):
    flight: dict                     # serialized flight snapshot (see routers/aerosync.py)
    case_id: str
    resource_data: dict               # engineers/parts/spare_aircraft, fetched from DB by the router
    maintenance_output: str
    scheduling_output: str
    resource_output: str
    decision_output: str
    retrieved: dict                  # per-agent retrieved regulatory context, for traceability
    escalation_required: bool
    recovery_option: Optional[dict]
    final_delay_minutes: int
    regulatory_exposure_avoided_gbp: Optional[float]


def _route_after_scheduling(state: AerosyncState) -> str:
    """
    Real conditional branch: if Scheduling found no viable recovery option, there's
    nothing for the Resource Agent to sanity-check — skip straight to Decision
    Support, which will draft the escalation summary instead of a resolution.
    """
    return "decision_support" if state.get("escalation_required") else "resource"


def build_graph():
    graph = StateGraph(AerosyncState)

    graph.add_node("maintenance", maintenance_agent.run)
    graph.add_node("scheduling", scheduling_agent.run)
    graph.add_node("resource", resource_agent.run)
    graph.add_node("decision_support", decision_agent.run)

    graph.set_entry_point("maintenance")
    graph.add_edge("maintenance", "scheduling")
    graph.add_conditional_edges(
        "scheduling",
        _route_after_scheduling,
        {"resource": "resource", "decision_support": "decision_support"},
    )
    graph.add_edge("resource", "decision_support")
    graph.add_edge("decision_support", END)

    return graph.compile()


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph
