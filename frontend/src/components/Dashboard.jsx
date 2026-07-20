import { useEffect, useState } from "react";
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, PieChart, Pie, Cell, Legend,
} from "recharts";
import { getDashboardStats } from "../api.js";

const CAUSE_LABELS = {
  air_carrier: "Air Carrier",
  extreme_weather: "Extreme Weather",
  nas: "NAS (Airspace/ATC)",
  late_aircraft: "Late-Arriving Aircraft",
  security: "Security",
};

const OUTCOME_COLORS = { resolved: "#2DD4BF", escalated: "#FF5C5C", open: "#8FA1BE" };
const TOOLTIP_STYLE = { background: "#111E33", border: "1px solid #1D2E4C", color: "#E9EEF6" };
const AXIS_TICK = { fill: "#8FA1BE", fontSize: 11 };

function fmtMinutes(min) {
  if (min == null) return "—";
  return `${Math.floor(min / 60)}h ${min % 60}m`;
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getDashboardStats().then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="error-banner">Couldn't load dashboard ({error}).</p>;
  if (!data) return <p className="running-note">Loading dashboard…</p>;

  const causeData = data.delay_cause_breakdown.map((d) => ({
    name: CAUSE_LABELS[d.cause] || d.cause,
    count: d.count,
  }));
  const outcomeData = data.case_outcomes.filter((d) => d.count > 0);
  const trendData = data.cases_by_day.map((d) => ({ day: d.day.slice(5), count: d.count }));

  return (
    <div className="dashboard">
      <div className="kpi-grid">
        <KpiCard label="Flights tracked" value={data.total_flights} />
        <KpiCard label="Cases opened" value={data.total_cases} />
        <KpiCard label="Resolved" value={data.resolved_count} tone="ok" />
        <KpiCard label="Escalated" value={data.escalated_count} tone="risk" />
        <KpiCard
          label="Exposure avoided"
          value={`£${data.total_exposure_avoided_gbp.toLocaleString()}`}
          tone="ok"
        />
        <KpiCard label="Avg. final delay" value={fmtMinutes(data.avg_final_delay_minutes)} />
      </div>

      <div className="chart-grid">
        <div className="chart-card">
          <p className="chart-title">Cases opened over time</p>
          {trendData.length === 0 ? (
            <p className="chart-empty">No cases yet — trigger Aerosync on an eligible flight.</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={trendData} margin={{ top: 8, right: 12, left: -12, bottom: 8 }}>
                <CartesianGrid stroke="#1D2E4C" vertical={false} />
                <XAxis dataKey="day" tick={AXIS_TICK} />
                <YAxis allowDecimals={false} tick={AXIS_TICK} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Line type="monotone" dataKey="count" stroke="#FFB020" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-card">
          <p className="chart-title">Case outcomes</p>
          {outcomeData.length === 0 ? (
            <p className="chart-empty">No cases run yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={outcomeData}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  outerRadius={70}
                  label={(entry) => `${entry.status} (${entry.count})`}
                >
                  {outcomeData.map((entry) => (
                    <Cell key={entry.status} fill={OUTCOME_COLORS[entry.status] || "#8FA1BE"} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: 12, color: "#8FA1BE" }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-card span-2">
          <p className="chart-title">Delay cause (BTS taxonomy)</p>
          {causeData.length === 0 ? (
            <p className="chart-empty">No delay-cause data yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={causeData} margin={{ top: 8, right: 12, left: -12, bottom: 8 }}>
                <CartesianGrid stroke="#1D2E4C" vertical={false} />
                <XAxis dataKey="name" tick={AXIS_TICK} interval={0} angle={-15} textAnchor="end" height={50} />
                <YAxis allowDecimals={false} tick={AXIS_TICK} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar dataKey="count" fill="#FFB020" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="recent-cases">
        <p className="chart-title">Recent cases</p>
        {data.recent_cases.length === 0 ? (
          <p className="chart-empty">No cases yet.</p>
        ) : (
          <table className="cases-table">
            <thead>
              <tr>
                <th>Case</th>
                <th>Flight</th>
                <th>Status</th>
                <th>Final delay</th>
                <th>Exposure avoided</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_cases.map((c) => (
                <tr key={c.case_id}>
                  <td className="mono">{c.case_id}</td>
                  <td className="mono">{c.flight_number}</td>
                  <td>
                    <span className={`status-badge ${c.status === "resolved" ? "ok" : c.status === "escalated" ? "risk" : "minor"}`}>
                      {c.status}
                    </span>
                  </td>
                  <td className="mono">{fmtMinutes(c.final_delay_minutes)}</td>
                  <td className="mono">
                    {c.regulatory_exposure_avoided_gbp != null
                      ? `£${c.regulatory_exposure_avoided_gbp.toLocaleString()}`
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

function KpiCard({ label, value, tone }) {
  return (
    <div className={`kpi-card ${tone || ""}`}>
      <div className="kpi-value">{value}</div>
      <div className="kpi-label">{label}</div>
    </div>
  );
}
