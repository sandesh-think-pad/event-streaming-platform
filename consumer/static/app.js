const POLL_INTERVAL_MS = 2000;

function formatValue(reading) {
  if (reading.metric_type === "blood_pressure") {
    return `${reading.value.systolic}/${reading.value.diastolic} ${reading.unit}`;
  }
  return `${reading.value} ${reading.unit}`;
}

function formatTime(epochSeconds) {
  return new Date(epochSeconds * 1000).toLocaleTimeString();
}

async function refreshStats() {
  const res = await fetch("/api/stats");
  const stats = await res.json();
  document.getElementById("stats").innerHTML = `
    <span>Devices: ${stats.devices}</span>
    <span>Total events: ${stats.total_events}</span>
    <span class="badge normal">Normal ${stats.normal}</span>
    <span class="badge warning">Warning ${stats.warning}</span>
    <span class="badge critical">Critical ${stats.critical}</span>
  `;
}

async function refreshLatest() {
  const res = await fetch("/api/latest");
  const readings = await res.json();
  const grid = document.getElementById("latest-grid");
  grid.innerHTML = readings.map((r) => `
    <div class="card ${r.severity}">
      <div class="card-header">
        <strong>${r.patient_id}</strong>
        <span class="severity-tag ${r.severity}">${r.severity}</span>
      </div>
      <div class="device-type">${r.device_type.replace(/_/g, " ")}</div>
      <div class="value">${formatValue(r)}</div>
      <div class="timestamp">${formatTime(r.timestamp)}</div>
    </div>
  `).join("");
}

async function refreshEvents() {
  const res = await fetch("/api/events");
  const events = await res.json();
  const tbody = document.querySelector("#event-log tbody");
  tbody.innerHTML = events.map((e) => `
    <tr class="${e.severity}">
      <td>${formatTime(e.timestamp)}</td>
      <td>${e.patient_id}</td>
      <td>${e.device_id}</td>
      <td>${e.metric_type}</td>
      <td>${formatValue(e)}</td>
      <td>${e.severity}</td>
    </tr>
  `).join("");
}

async function tick() {
  try {
    await Promise.all([refreshStats(), refreshLatest(), refreshEvents()]);
  } catch (err) {
    console.error("dashboard refresh failed", err);
  }
}

tick();
setInterval(tick, POLL_INTERVAL_MS);
