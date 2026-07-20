import { useEffect, useState, useCallback } from "react";
import OpsBoard from "./components/OpsBoard.jsx";
import AgentConsole from "./components/AgentConsole.jsx";
import AddFlightForm from "./components/AddFlightForm.jsx";
import Dashboard from "./components/Dashboard.jsx";
import ResourcesPanel from "./components/ResourcesPanel.jsx";
import { getFlights, runAerosync } from "./api.js";

export default function App() {
  const [view, setView] = useState("board"); // "board" | "dashboard"
  const [flights, setFlights] = useState([]);
  const [loadError, setLoadError] = useState(null);
  const [runningId, setRunningId] = useState(null);
  const [runResult, setRunResult] = useState(null);
  const [runError, setRunError] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const data = await getFlights();
      setFlights(data);
      setLoadError(null);
    } catch (e) {
      setLoadError(e.message);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function handleRun(flightId) {
    setRunningId(flightId);
    setRunError(null);
    try {
      const result = await runAerosync(flightId);
      setRunResult(result);
      await refresh();
    } catch (e) {
      setRunError(e.message);
    } finally {
      setRunningId(null);
    }
  }

  return (
    <div className="app">
      <div className="topbar">
        <div className="topbar__inner">
          <div className="brand">
            <div className="brand__mark">
              AERO<span>SYNC</span>
            </div>
            <div className="brand__tag">Flight Disruption Operations</div>
          </div>
          <div className="top-right">
            <nav className="view-tabs">
              <button
                className={`view-tab ${view === "board" ? "active" : ""}`}
                onClick={() => setView("board")}
              >
                Ops Board
              </button>
              <button
                className={`view-tab ${view === "dashboard" ? "active" : ""}`}
                onClick={() => setView("dashboard")}
              >
                Dashboard
              </button>
              <button
                className={`view-tab ${view === "resources" ? "active" : ""}`}
                onClick={() => setView("resources")}
              >
                Resources
              </button>
            </nav>
            <div className="pill">
              <span className="pill__dot" />
              {flights.length} flights on board
            </div>
          </div>
        </div>
      </div>

      <div className="wrap">
        {view === "resources" ? (
          <section>
            <p className="eyebrow">Engineers · Parts · Spare Aircraft</p>
            <h2 className="section-title">What Scheduling actually checks</h2>
            <ResourcesPanel />
          </section>
        ) : view === "dashboard" ? (
          <section>
            <p className="eyebrow">Operations Dashboard</p>
            <h2 className="section-title">Across every case, not just one</h2>
            <p className="section-sub">
              Computed live from the database — run more cases from the Ops Board and these
              numbers update.
            </p>
            <Dashboard key={flights.length} />
          </section>
        ) : (
        <>
        <section>
          <p className="eyebrow">Live Ops Board</p>
          <h2 className="section-title">Every flight, one platform</h2>
          <p className="section-sub">
            Any flight that crosses the two-hour delay mark is eligible — click{" "}
            <strong>Run Aerosync</strong> on any of them, not just one fixed case.
          </p>
          {loadError && (
            <p className="error-banner">
              Couldn't reach the backend ({loadError}). Is the FastAPI server running on{" "}
              <code>localhost:8000</code>?
            </p>
          )}
          <div className="board-toolbar">
            <AddFlightForm onCreated={refresh} />
          </div>
          <OpsBoard flights={flights} onRun={handleRun} runningId={runningId} />
        </section>

        {runError && <p className="error-banner">{runError}</p>}

        {runningId && (
          <section>
            <p className="running-note">
              Running Maintenance → Scheduling → Resource → Decision Support against your
              local Ollama model — this calls a real LLM four times in sequence, so it can
              take anywhere from a few seconds to a couple of minutes depending on your
              hardware.
            </p>
          </section>
        )}

        {runResult && (
          <section>
            <p className="eyebrow">Case {runResult.case.case_id}</p>
            <h2 className="section-title">Four agents, one continuous decision</h2>
            <AgentConsole
              flight={runResult.flight}
              caseData={runResult.case}
              agentRuns={runResult.agent_runs}
            />
          </section>
        )}
        </>
        )}
      </div>

      <footer>
        <p>
          Aerosync — LangGraph + Ollama (Llama 3.1 8B) + Chroma + PostgreSQL + FastAPI +
          React. Regulatory thresholds and delay-cause taxonomy are real published figures;
          spare-aircraft/crew data is simulated (that data is proprietary to each airline,
          not public).
        </p>
      </footer>
    </div>
  );
}
