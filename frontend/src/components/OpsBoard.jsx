export default function OpsBoard({ flights, onRun, runningId }) {
  return (
    <div className="board">
      <div className="board__head">
        <div>Flight</div>
        <div>Aircraft</div>
        <div>Status</div>
        <div>Delay</div>
        <div></div>
      </div>

      {flights.map((f) => (
        <div
          key={f.id}
          className={`board-row ${f.is_aerosync_eligible && f.status !== "resolved" && f.status !== "escalated" ? "flagged" : ""}`}
        >
          <div>
            <div className="flight-id">{f.flight_number}</div>
            <div className="flight-route">
              {f.origin_iata} → {f.destination_iata}
            </div>
          </div>
          <div className="flight-craft">
            {f.aircraft_type} · {f.tail_number}
          </div>
          <div>
            <StatusBadge status={f.status} />
          </div>
          <div className={`delay-figure ${f.delay_minutes >= 120 ? "risk" : ""}`}>
            {f.delay_minutes > 0 ? `${Math.floor(f.delay_minutes / 60)}h ${f.delay_minutes % 60}m` : "—"}
          </div>
          <div className="board-action">
            {f.is_aerosync_eligible && f.status !== "resolved" && f.status !== "escalated" && (
              <button
                className="btn btn-primary"
                disabled={runningId === f.id}
                onClick={() => onRun(f.id)}
              >
                {runningId === f.id ? "Running…" : "Run Aerosync"}
              </button>
            )}
            {f.status === "resolved" && <span className="status-badge ok">Resolved</span>}
            {f.status === "escalated" && <span className="status-badge risk">Escalated</span>}
          </div>
        </div>
      ))}
    </div>
  );
}

function StatusBadge({ status }) {
  const map = {
    on_time: { cls: "ok", label: "On time" },
    boarding: { cls: "ok", label: "Boarding" },
    minor_delay: { cls: "minor", label: "Minor delay" },
    aerosync_triggered: { cls: "risk", label: "Aerosync engaged" },
    resolved: { cls: "ok", label: "Resolved" },
    escalated: { cls: "risk", label: "Escalated" },
  };
  const { cls, label } = map[status] || { cls: "minor", label: status };
  return (
    <span className={`status-badge ${cls}`}>
      <span className="status-dot" />
      {label}
    </span>
  );
}
