"""
Honesty note: an airline's real spare-aircraft pool, parts inventory, and engineer
roster live in proprietary internal systems (fleet/ops platforms, an MRO system like
AMOS or TRAX) — there is no public API for this, and there shouldn't be. The DATA is
simulated (see models.Engineer, models.PartInventory, models.SpareAircraft, and the
seed rows in seed_data.py) — but it's real, queryable, addable database data, not a
fixed Python constant. Add an engineer or part through POST /resources/engineers or
POST /resources/parts (or the "+ Add Resource" form in the UI) and it's immediately
available to every subsequent Aerosync run — no code change or restart needed.

Two independent recovery paths are modeled, matching how a real ops team actually
thinks about a disruption:
  1. SWAP    — put passengers on a different, healthy aircraft.
  2. REPAIR  — fix the reported fault in place, if a qualified engineer and the
               needed part are both available at that airport.
`find_best_recovery_option` evaluates both and returns whichever resolves faster —
it is NOT a fallback chain; a fast on-stand repair can legitimately beat a slower
aircraft swap, and the code reflects that rather than always preferring one path.

This module takes plain dicts/lists (already fetched from the DB by the caller,
typically routers/aerosync.py) rather than a DB session directly — it's called from
inside the LangGraph pipeline, which deliberately stays DB-agnostic and only ever
touches plain state dicts, consistent with every other agent module.
"""

# --- Path 1: aircraft swap ---------------------------------------------------

def find_swap_option(flight: dict, spare_aircraft: list[dict]) -> dict | None:
    match = next(
        (
            s for s in spare_aircraft
            if s["airport_iata"] == flight["origin_iata"] and s["aircraft_type"] == flight["aircraft_type"]
        ),
        None,
    )
    if not match:
        return None

    return {
        "type": "swap",
        "description": f"Swap to spare aircraft {match['tail_number']} ({match.get('notes') or 'no notes'})",
        "substitute_tail": match["tail_number"],
        "substitute_icao24": match.get("substitute_icao24"),
        "projected_delay_minutes": flight["delay_minutes"] + match["available_from_minutes"] + 40,
    }


# --- Path 2: repair in place --------------------------------------------------

# Keyword -> component category. Checked in this order so a fault mentioning
# both "hydraulic" and "sensor" resolves to hydraulics, not avionics.
COMPONENT_KEYWORDS = [
    ("hydraulic", ["hydraulic", "hyd "]),
    ("engine", ["engine", "oil pressure"]),
    ("apu", ["apu"]),
    ("avionics", ["avionics", "sensor", "display", "navigation", "electrical"]),
]

FIXED_INSTALL_AND_VERIFY_MINUTES = 30


def infer_component(fault_description: str | None) -> str | None:
    if not fault_description:
        return None
    text = fault_description.lower()
    for component, patterns in COMPONENT_KEYWORDS:
        if any(p in text for p in patterns):
            return component
    return None


def _find_qualified_engineer(airport_iata: str, component: str, engineers: list[dict]) -> dict | None:
    candidates = [
        e for e in engineers
        if e["base_iata"] == airport_iata and component in (e.get("specialization_list") or [])
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda e: e["available_in_minutes"])


def find_repair_option(flight: dict, engineers: list[dict], parts_inventory: list[dict]) -> dict | None:
    component = infer_component(flight.get("fault_description"))
    if not component:
        return None  # no fault reported, or nothing in the vocabulary to match

    engineer = _find_qualified_engineer(flight["origin_iata"], component, engineers)
    if not engineer:
        return None  # no qualified engineer at this airport for this fault type

    part = next(
        (p for p in parts_inventory if p["airport_iata"] == flight["origin_iata"] and p["component"] == component),
        None,
    )
    if not part:
        return None  # no parts data for this airport/component at all
    part_wait_minutes = 0 if part["on_hand"] > 0 else part["lead_time_minutes"]

    total_minutes = engineer["available_in_minutes"] + part_wait_minutes + FIXED_INSTALL_AND_VERIFY_MINUTES
    return {
        "type": "repair",
        "description": (
            f"Repair in place: {engineer['name']} ({engineer['specializations']}), "
            f"part {part['part_number']} "
            + ("in stock" if part["on_hand"] > 0 else f"ETA {part['lead_time_minutes']}min")
        ),
        "engineer": engineer["name"],
        "part_number": part["part_number"],
        "part_in_stock": part["on_hand"] > 0,
        "projected_delay_minutes": flight["delay_minutes"] + total_minutes,
    }


# --- Combined decision --------------------------------------------------------

def find_best_recovery_option(flight: dict, resource_data: dict) -> dict | None:
    """Evaluate both paths against the real (DB-fetched) resource data and return
    whichever resolves faster. Either, both, or neither may exist — that's a real
    outcome, not an error."""
    swap = find_swap_option(flight, resource_data.get("spare_aircraft", []))
    repair = find_repair_option(
        flight, resource_data.get("engineers", []), resource_data.get("parts_inventory", [])
    )
    options = [o for o in (swap, repair) if o]
    if not options:
        return None
    return min(options, key=lambda o: o["projected_delay_minutes"])
