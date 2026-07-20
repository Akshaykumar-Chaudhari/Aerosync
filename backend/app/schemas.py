import datetime as dt
from pydantic import BaseModel, ConfigDict


class AirportOut(BaseModel):
    iata: str
    icao: str | None
    name: str
    municipality: str | None
    country: str | None
    lat: float
    lon: float

    model_config = ConfigDict(from_attributes=True)


class FlightOut(BaseModel):
    id: int
    flight_number: str
    airline_name: str
    origin_iata: str
    destination_iata: str
    aircraft_type: str
    tail_number: str
    passenger_count: int
    scheduled_departure: dt.datetime
    status: str
    delay_minutes: int
    delay_cause_category: str | None
    fault_description: str | None
    is_aerosync_eligible: bool

    model_config = ConfigDict(from_attributes=True)


class FlightCreate(BaseModel):
    flight_number: str
    airline_name: str
    origin_iata: str
    destination_iata: str
    aircraft_type: str
    tail_number: str
    passenger_count: int = 180
    delay_minutes: int = 0
    delay_cause_category: str | None = None  # air_carrier | extreme_weather | nas | late_aircraft | security
    fault_description: str | None = None


class EngineerOut(BaseModel):
    id: int
    name: str
    base_iata: str
    specializations: str
    available_in_minutes: int

    model_config = ConfigDict(from_attributes=True)


class EngineerCreate(BaseModel):
    name: str
    base_iata: str
    specializations: str  # comma-separated: "hydraulic,avionics"
    available_in_minutes: int = 20


class PartInventoryOut(BaseModel):
    id: int
    airport_iata: str
    component: str
    part_number: str
    on_hand: int
    lead_time_minutes: int

    model_config = ConfigDict(from_attributes=True)


class PartInventoryCreate(BaseModel):
    airport_iata: str
    component: str  # hydraulic | engine | apu | avionics
    part_number: str
    on_hand: int = 1
    lead_time_minutes: int = 180


class SpareAircraftOut(BaseModel):
    id: int
    airport_iata: str
    aircraft_type: str
    tail_number: str
    substitute_icao24: str | None
    available_from_minutes: int
    notes: str | None

    model_config = ConfigDict(from_attributes=True)


class SpareAircraftCreate(BaseModel):
    airport_iata: str
    aircraft_type: str
    tail_number: str
    substitute_icao24: str | None = None
    available_from_minutes: int = 20
    notes: str | None = None


class AgentRunOut(BaseModel):
    agent_name: str
    input_summary: str
    output_summary: str
    retrieved_context: str | None
    created_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


class CaseLogOut(BaseModel):
    case_id: str
    status: str
    opened_at: dt.datetime
    closed_at: dt.datetime | None
    resolution_summary: str | None
    projected_delay_minutes_unmanaged: int | None
    final_delay_minutes: int | None
    regulatory_exposure_avoided_gbp: float | None
    escalation_required: bool

    model_config = ConfigDict(from_attributes=True)


class AerosyncRunResponse(BaseModel):
    flight: FlightOut
    case: CaseLogOut
    agent_runs: list[AgentRunOut]


class DelayCauseCount(BaseModel):
    cause: str
    count: int


class CaseOutcomeCount(BaseModel):
    status: str
    count: int


class CasesByDay(BaseModel):
    day: str
    count: int


class RecentCase(BaseModel):
    case_id: str
    flight_number: str | None
    status: str
    final_delay_minutes: int | None
    regulatory_exposure_avoided_gbp: float | None
    opened_at: dt.datetime
    closed_at: dt.datetime | None


class DashboardStats(BaseModel):
    total_flights: int
    total_cases: int
    resolved_count: int
    escalated_count: int
    open_count: int
    total_exposure_avoided_gbp: float
    avg_final_delay_minutes: float | None
    delay_cause_breakdown: list[DelayCauseCount]
    case_outcomes: list[CaseOutcomeCount]
    cases_by_day: list[CasesByDay]
    recent_cases: list[RecentCase]
