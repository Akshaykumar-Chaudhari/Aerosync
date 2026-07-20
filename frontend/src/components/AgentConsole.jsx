const AGENT_META = {
  maintenance: { tag: "MAINT", title: "Maintenance Agent" },
  scheduling: { tag: "SKED", title: "Scheduling Agent" },
  resource: { tag: "RSRC", title: "Resource Agent" },
  decision_support: { tag: "DSPT", title: "Decision Support Agent" },
};

const SEQUENCE = ["maintenance", "scheduling", "resource", "decision_support"];

export default function AgentConsole({ flight, caseData, agentRuns }) {
  const runsByAgent = Object.fromEntries(agentRuns.map((r) => [r.agent_name, r]));
  const skipped = SEQUENCE.filter((a) => !runsByAgent[a]);

  return (
    <div className="console">
      <div className="flight-summary">
        <div className="fs-route">
          {flight.origin_iata} → {flight.destination_iata}
          <small>
            {flight.flight_number} · {flight.aircraft_type} · Tail {flight.tail_number} ·{" "}
            {flight.passenger_count} pax
          </small>
        </div>
        <div className="fs-meta">
          <div>
            <span>Case</span>
            <b>{caseData.case_id}</b>
          </div>
          <div>
            <span>Fault</span>
            <b>{flight.fault_description || "No technical fault (see delay cause)"}</b>
          </div>
          <div>
            <span>Final delay</span>
            <b>
              {caseData.final_delay_minutes != null
                ? `${Math.floor(caseData.final_delay_minutes / 60)}h ${caseData.final_delay_minutes % 60}m`
                : "—"}
            </b>
          </div>
          <div>
            <span>Case status</span>
            <b>{caseData.status}</b>
          </div>
        </div>
      </div>

      <div className="stations">
        {SEQUENCE.map((agentName) => {
          const meta = AGENT_META[agentName];
          const run = runsByAgent[agentName];
          const isSkipped = !run;
          return (
            <div key={agentName} className={`station ${run ? "done" : "skipped"}`}>
              <div className="station__head">
                <span className="station__tag">{meta.tag}</span>
                <span className="light" />
              </div>
              <div className="station__title">{meta.title}</div>
              {isSkipped ? (
                <p className="station__waiting">
                  Skipped — no recovery option, escalated straight to Decision Support
                </p>
              ) : (
                <p className="station__output">{run.output_summary}</p>
              )}
            </div>
          );
        })}
      </div>

      {caseData.escalation_required && (
        <div className="escalation-banner">
          This case required escalation — Scheduling found no viable recovery option, so it
          was routed straight to Decision Support instead of Resource.
        </div>
      )}

      <div className="log-box">
        <p className="log-line show">
          <span className="dim">&gt;</span> case {caseData.case_id} — {caseData.status}
        </p>
        {caseData.regulatory_exposure_avoided_gbp != null && (
          <p className="log-line show">
            <span className="dim">&gt;</span> regulatory exposure avoided: £
            {caseData.regulatory_exposure_avoided_gbp.toLocaleString()}
          </p>
        )}
        {caseData.resolution_summary && (
          <p className="log-line show decision-text">{caseData.resolution_summary}</p>
        )}
      </div>
    </div>
  );
}
