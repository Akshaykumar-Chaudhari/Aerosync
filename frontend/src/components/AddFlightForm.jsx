import { useEffect, useState } from "react";
import { getAirports, createFlight } from "../api.js";

const DELAY_CAUSES = [
  { value: "", label: "— none / not applicable —" },
  { value: "air_carrier", label: "Air Carrier (maintenance, crew, etc.)" },
  { value: "extreme_weather", label: "Extreme Weather" },
  { value: "nas", label: "National Aviation System (ATC/airspace)" },
  { value: "late_aircraft", label: "Late-Arriving Aircraft" },
  { value: "security", label: "Security" },
];

const EMPTY_FORM = {
  flight_number: "",
  airline_name: "",
  origin_iata: "",
  destination_iata: "",
  aircraft_type: "",
  tail_number: "",
  passenger_count: 180,
  delay_minutes: 0,
  delay_cause_category: "",
  fault_description: "",
};

export default function AddFlightForm({ onCreated }) {
  const [open, setOpen] = useState(false);
  const [airports, setAirports] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (open && airports.length === 0) {
      getAirports()
        .then(setAirports)
        .catch((e) => setError(`Couldn't load airports: ${e.message}`));
    }
  }, [open, airports.length]);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const payload = {
        ...form,
        passenger_count: Number(form.passenger_count),
        delay_minutes: Number(form.delay_minutes),
        delay_cause_category: form.delay_cause_category || null,
        fault_description: form.fault_description || null,
      };
      await createFlight(payload);
      setForm(EMPTY_FORM);
      setOpen(false);
      onCreated?.();
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (!open) {
    return (
      <button className="btn btn-ghost" onClick={() => setOpen(true)}>
        + Add Flight
      </button>
    );
  }

  return (
    <form className="add-flight-form" onSubmit={handleSubmit}>
      <div className="add-flight-grid">
        <label>
          Flight number
          <input
            required
            value={form.flight_number}
            onChange={(e) => update("flight_number", e.target.value.toUpperCase())}
            placeholder="e.g. MA401"
          />
        </label>
        <label>
          Airline
          <input
            required
            value={form.airline_name}
            onChange={(e) => update("airline_name", e.target.value)}
            placeholder="e.g. Meridian Airways"
          />
        </label>
        <label>
          Origin airport
          <select
            required
            value={form.origin_iata}
            onChange={(e) => update("origin_iata", e.target.value)}
          >
            <option value="">Select…</option>
            {airports.map((a) => (
              <option key={a.iata} value={a.iata}>
                {a.iata} — {a.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Destination airport
          <select
            required
            value={form.destination_iata}
            onChange={(e) => update("destination_iata", e.target.value)}
          >
            <option value="">Select…</option>
            {airports.map((a) => (
              <option key={a.iata} value={a.iata}>
                {a.iata} — {a.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Aircraft type
          <input
            required
            value={form.aircraft_type}
            onChange={(e) => update("aircraft_type", e.target.value)}
            placeholder="e.g. Boeing 777-300ER"
          />
        </label>
        <label>
          Tail number
          <input
            required
            value={form.tail_number}
            onChange={(e) => update("tail_number", e.target.value.toUpperCase())}
            placeholder="e.g. G-MAEH"
          />
        </label>
        <label>
          Passengers
          <input
            type="number"
            min="1"
            required
            value={form.passenger_count}
            onChange={(e) => update("passenger_count", e.target.value)}
          />
        </label>
        <label>
          Delay so far (minutes)
          <input
            type="number"
            min="0"
            required
            value={form.delay_minutes}
            onChange={(e) => update("delay_minutes", e.target.value)}
          />
          <small>120+ makes it Aerosync-eligible</small>
        </label>
        <label>
          Delay cause
          <select
            value={form.delay_cause_category}
            onChange={(e) => update("delay_cause_category", e.target.value)}
          >
            {DELAY_CAUSES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className="span-2">
          Fault description (optional — feeds the Maintenance Agent)
          <textarea
            rows={2}
            value={form.fault_description}
            onChange={(e) => update("fault_description", e.target.value)}
            placeholder="e.g. Hydraulic pressure sensor flagged during walk-around"
          />
        </label>
      </div>

      {error && <p className="error-banner">{error}</p>}

      <div className="add-flight-actions">
        <button type="button" className="btn btn-ghost" onClick={() => setOpen(false)}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Adding…" : "Add Flight"}
        </button>
      </div>
    </form>
  );
}
