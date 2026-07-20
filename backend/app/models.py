import datetime as dt

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
)
from sqlalchemy.orm import relationship

from app.database import Base


class Airport(Base):
    """Seeded from the real, public OurAirports dataset (see data_sources/ourairports.py)."""
    __tablename__ = "airports"

    iata = Column(String(3), primary_key=True)
    icao = Column(String(4))
    name = Column(String(255))
    municipality = Column(String(255))
    country = Column(String(2))
    lat = Column(Float)
    lon = Column(Float)


class Flight(Base):
    __tablename__ = "flights"

    id = Column(Integer, primary_key=True, index=True)
    flight_number = Column(String(10), unique=True, index=True, nullable=False)
    airline_name = Column(String(120), nullable=False)

    origin_iata = Column(String(3), ForeignKey("airports.iata"), nullable=False)
    destination_iata = Column(String(3), ForeignKey("airports.iata"), nullable=False)

    aircraft_type = Column(String(60), nullable=False)
    tail_number = Column(String(10), nullable=False)
    passenger_count = Column(Integer, default=0)

    scheduled_departure = Column(DateTime, nullable=False)

    # operational state — this is what changes as a case progresses
    status = Column(String(30), default="on_time")  # on_time | boarding | minor_delay | aerosync_triggered | resolved
    delay_minutes = Column(Integer, default=0)

    # BTS 14 CFR 234 delay-cause taxonomy: air_carrier | extreme_weather | nas | late_aircraft | security
    delay_cause_category = Column(String(30), nullable=True)
    fault_description = Column(Text, nullable=True)

    origin = relationship("Airport", foreign_keys=[origin_iata])
    destination = relationship("Airport", foreign_keys=[destination_iata])
    agent_runs = relationship("AgentRun", back_populates="flight")
    case = relationship("CaseLog", back_populates="flight", uselist=False)

    @property
    def is_aerosync_eligible(self) -> bool:
        """Any flight crossing the 2-hour mark is eligible — not a hardcoded single case."""
        return self.delay_minutes >= 120


class Engineer(Base):
    """Simulated MRO roster (see honesty note in agents/recovery_options.py) —
    now DB-backed so new engineers can be added through the platform, not just
    by editing Python."""
    __tablename__ = "engineers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    base_iata = Column(String(3), ForeignKey("airports.iata"), nullable=False)
    # comma-separated component tags: hydraulic, engine, apu, avionics
    specializations = Column(String(255), nullable=False)
    available_in_minutes = Column(Integer, default=20)

    base = relationship("Airport", foreign_keys=[base_iata])

    @property
    def specialization_list(self) -> list[str]:
        return [s.strip() for s in self.specializations.split(",") if s.strip()]


class PartInventory(Base):
    """Simulated parts stock per airport/component — DB-backed for the same reason."""
    __tablename__ = "parts_inventory"

    id = Column(Integer, primary_key=True, index=True)
    airport_iata = Column(String(3), ForeignKey("airports.iata"), nullable=False)
    component = Column(String(30), nullable=False)  # hydraulic | engine | apu | avionics
    part_number = Column(String(60), nullable=False)
    on_hand = Column(Integer, default=0)
    lead_time_minutes = Column(Integer, default=180)  # if on_hand == 0

    airport = relationship("Airport", foreign_keys=[airport_iata])


class SpareAircraft(Base):
    """Simulated spare-aircraft pool — DB-backed for the same reason."""
    __tablename__ = "spare_aircraft"

    id = Column(Integer, primary_key=True, index=True)
    airport_iata = Column(String(3), ForeignKey("airports.iata"), nullable=False)
    aircraft_type = Column(String(60), nullable=False)
    tail_number = Column(String(10), nullable=False)
    substitute_icao24 = Column(String(10), nullable=True)
    available_from_minutes = Column(Integer, default=20)
    notes = Column(String(255), nullable=True)

    airport = relationship("Airport", foreign_keys=[airport_iata])


class AgentRun(Base):
    """One row per agent execution, so any flight's pipeline history can be audited."""
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    flight_id = Column(Integer, ForeignKey("flights.id"), nullable=False)
    case_id = Column(String(40), index=True, nullable=False)

    agent_name = Column(String(30), nullable=False)  # maintenance | scheduling | resource | decision_support
    input_summary = Column(Text)
    output_summary = Column(Text)
    retrieved_context = Column(Text, nullable=True)  # what the vector store returned, for traceability

    created_at = Column(DateTime, default=lambda: dt.datetime.now(dt.timezone.utc))

    flight = relationship("Flight", back_populates="agent_runs")


class CaseLog(Base):
    """The running record for a disruption case, one per flight-delay event."""
    __tablename__ = "case_logs"

    id = Column(Integer, primary_key=True, index=True)
    flight_id = Column(Integer, ForeignKey("flights.id"), unique=True, nullable=False)
    case_id = Column(String(40), unique=True, index=True, nullable=False)

    opened_at = Column(DateTime, default=lambda: dt.datetime.now(dt.timezone.utc))
    closed_at = Column(DateTime, nullable=True)

    status = Column(String(20), default="open")  # open | resolved | escalated
    resolution_summary = Column(Text, nullable=True)
    projected_delay_minutes_unmanaged = Column(Integer, nullable=True)
    final_delay_minutes = Column(Integer, nullable=True)
    regulatory_exposure_avoided_gbp = Column(Float, nullable=True)
    escalation_required = Column(Boolean, default=False)

    flight = relationship("Flight", back_populates="case")
