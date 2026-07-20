const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function handle(resp) {
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      const body = await resp.json();
      detail = body.detail || detail;
    } catch (_) {
      /* ignore */
    }
    const err = new Error(detail);
    err.status = resp.status;
    throw err;
  }
  return resp.json();
}

export async function getFlights() {
  return handle(await fetch(`${BASE_URL}/flights`));
}

export async function getFlight(id) {
  return handle(await fetch(`${BASE_URL}/flights/${id}`));
}

export async function runAerosync(flightId) {
  return handle(
    await fetch(`${BASE_URL}/aerosync/run/${flightId}`, { method: "POST" })
  );
}

export async function createFlight(payload) {
  return handle(
    await fetch(`${BASE_URL}/flights`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function getAirports() {
  return handle(await fetch(`${BASE_URL}/data/airports`));
}

export async function getDashboardStats() {
  return handle(await fetch(`${BASE_URL}/dashboard/stats`));
}

export async function getEngineers() {
  return handle(await fetch(`${BASE_URL}/resources/engineers`));
}

export async function createEngineer(payload) {
  return handle(
    await fetch(`${BASE_URL}/resources/engineers`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function getParts() {
  return handle(await fetch(`${BASE_URL}/resources/parts`));
}

export async function createPart(payload) {
  return handle(
    await fetch(`${BASE_URL}/resources/parts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function getSpareAircraft() {
  return handle(await fetch(`${BASE_URL}/resources/spare-aircraft`));
}

export async function createSpareAircraft(payload) {
  return handle(
    await fetch(`${BASE_URL}/resources/spare-aircraft`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function getDashboardSummary() {
  return handle(await fetch(`${BASE_URL}/dashboard/summary`));
}
