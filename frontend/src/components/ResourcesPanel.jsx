import { useEffect, useState, useCallback } from "react";
import {
  getEngineers, createEngineer, getParts, createPart, getSpareAircraft, createSpareAircraft, getAirports,
} from "../api.js";

const COMPONENTS = ["hydraulic", "engine", "apu", "avionics"];

export default function ResourcesPanel() {
  const [airports, setAirports] = useState([]);
  const [engineers, setEngineers] = useState([]);
  const [parts, setParts] = useState([]);
  const [spares, setSpares] = useState([]);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const [a, e, p, s] = await Promise.all([
        getAirports(), getEngineers(), getParts(), getSpareAircraft(),
      ]);
      setAirports(a);
      setEngineers(e);
      setParts(p);
      setSpares(s);
      setError(null);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return (
    <div className="resources-panel">
      <p className="section-sub">
        This is the data Scheduling checks before deciding whether a fault can be fixed
        in place or the aircraft swapped — and, failing both, before it escalates. Add
        an engineer, a part, or a spare aircraft here and it's available to every
        Aerosync run immediately, no restart needed.
      </p>
      {error && <p className="error-banner">Couldn't load resources ({error}).</p>}

      <div className="resource-grid">
        <EngineerSection airports={airports} engineers={engineers} onAdded={refresh} />
        <PartSection airports={airports} parts={parts} onAdded={refresh} />
        <SpareAircraftSection airports={airports} spares={spares} onAdded={refresh} />
      </div>
    </div>
  );
}

function EngineerSection({ airports, engineers, onAdded }) {
  const [form, setForm] = useState({ name: "", base_iata: "", specializations: [], available_in_minutes: 20 });
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  function toggleSpec(c) {
    setForm((f) => ({
      ...f,
      specializations: f.specializations.includes(c)
        ? f.specializations.filter((s) => s !== c)
        : [...f.specializations, c],
    }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await createEngineer({ ...form, specializations: form.specializations.join(",") });
      setForm({ name: "", base_iata: "", specializations: [], available_in_minutes: 20 });
      onAdded();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="resource-card">
      <p className="chart-title">Engineers ({engineers.length})</p>
      <ul className="resource-list">
        {engineers.map((e) => (
          <li key={e.id}>
            <span className="mono">{e.name}</span> — {e.base_iata} — {e.specializations}{" "}
            <span className="dim-text">({e.available_in_minutes}min)</span>
          </li>
        ))}
      </ul>
      <form className="resource-form" onSubmit={handleSubmit}>
        <input required placeholder="Name" value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} />
        <select required value={form.base_iata} onChange={(e) => setForm((f) => ({ ...f, base_iata: e.target.value }))}>
          <option value="">Base airport…</option>
          {airports.map((a) => (
            <option key={a.iata} value={a.iata}>{a.iata}</option>
          ))}
        </select>
        <div className="chip-row">
          {COMPONENTS.map((c) => (
            <button
              type="button"
              key={c}
              className={`chip ${form.specializations.includes(c) ? "chip-active" : ""}`}
              onClick={() => toggleSpec(c)}
            >
              {c}
            </button>
          ))}
        </div>
        <input
          type="number" min="0" required placeholder="Available in (minutes)"
          value={form.available_in_minutes}
          onChange={(e) => setForm((f) => ({ ...f, available_in_minutes: e.target.value }))}
        />
        {error && <p className="error-banner">{error}</p>}
        <button className="btn btn-primary" disabled={submitting || form.specializations.length === 0}>
          {submitting ? "Adding…" : "Add Engineer"}
        </button>
      </form>
    </div>
  );
}

function PartSection({ airports, parts, onAdded }) {
  const [form, setForm] = useState({ airport_iata: "", component: "", part_number: "", on_hand: 1, lead_time_minutes: 180 });
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await createPart({
        ...form,
        on_hand: Number(form.on_hand),
        lead_time_minutes: Number(form.lead_time_minutes),
      });
      setForm({ airport_iata: "", component: "", part_number: "", on_hand: 1, lead_time_minutes: 180 });
      onAdded();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="resource-card">
      <p className="chart-title">Parts inventory ({parts.length})</p>
      <ul className="resource-list">
        {parts.map((p) => (
          <li key={p.id}>
            <span className="mono">{p.part_number}</span> — {p.airport_iata} — {p.component} —{" "}
            {p.on_hand > 0 ? `${p.on_hand} in stock` : `ETA ${p.lead_time_minutes}min`}
          </li>
        ))}
      </ul>
      <form className="resource-form" onSubmit={handleSubmit}>
        <select required value={form.airport_iata} onChange={(e) => setForm((f) => ({ ...f, airport_iata: e.target.value }))}>
          <option value="">Airport…</option>
          {airports.map((a) => (
            <option key={a.iata} value={a.iata}>{a.iata}</option>
          ))}
        </select>
        <select required value={form.component} onChange={(e) => setForm((f) => ({ ...f, component: e.target.value }))}>
          <option value="">Component…</option>
          {COMPONENTS.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <input required placeholder="Part number" value={form.part_number} onChange={(e) => setForm((f) => ({ ...f, part_number: e.target.value }))} />
        <input type="number" min="0" required placeholder="On hand" value={form.on_hand} onChange={(e) => setForm((f) => ({ ...f, on_hand: e.target.value }))} />
        <input type="number" min="0" required placeholder="Lead time if out of stock (min)" value={form.lead_time_minutes} onChange={(e) => setForm((f) => ({ ...f, lead_time_minutes: e.target.value }))} />
        {error && <p className="error-banner">{error}</p>}
        <button className="btn btn-primary" disabled={submitting}>{submitting ? "Adding…" : "Add Part"}</button>
      </form>
    </div>
  );
}

function SpareAircraftSection({ airports, spares, onAdded }) {
  const [form, setForm] = useState({ airport_iata: "", aircraft_type: "", tail_number: "", available_from_minutes: 20, notes: "" });
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await createSpareAircraft({ ...form, available_from_minutes: Number(form.available_from_minutes) });
      setForm({ airport_iata: "", aircraft_type: "", tail_number: "", available_from_minutes: 20, notes: "" });
      onAdded();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="resource-card">
      <p className="chart-title">Spare aircraft ({spares.length})</p>
      <ul className="resource-list">
        {spares.map((s) => (
          <li key={s.id}>
            <span className="mono">{s.tail_number}</span> — {s.airport_iata} — {s.aircraft_type} —{" "}
            {s.available_from_minutes}min
          </li>
        ))}
      </ul>
      <form className="resource-form" onSubmit={handleSubmit}>
        <select required value={form.airport_iata} onChange={(e) => setForm((f) => ({ ...f, airport_iata: e.target.value }))}>
          <option value="">Airport…</option>
          {airports.map((a) => (
            <option key={a.iata} value={a.iata}>{a.iata}</option>
          ))}
        </select>
        <input required placeholder="Aircraft type" value={form.aircraft_type} onChange={(e) => setForm((f) => ({ ...f, aircraft_type: e.target.value }))} />
        <input required placeholder="Tail number" value={form.tail_number} onChange={(e) => setForm((f) => ({ ...f, tail_number: e.target.value.toUpperCase() }))} />
        <input type="number" min="0" required placeholder="Available in (minutes)" value={form.available_from_minutes} onChange={(e) => setForm((f) => ({ ...f, available_from_minutes: e.target.value }))} />
        <input placeholder="Notes (optional)" value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
        {error && <p className="error-banner">{error}</p>}
        <button className="btn btn-primary" disabled={submitting}>{submitting ? "Adding…" : "Add Spare Aircraft"}</button>
      </form>
    </div>
  );
}
