"use strict";
const main = document.querySelector("main");
const notice = document.querySelector("#notice");
const titles = { overview: "Overview", services: "Services", incidents: "Incidents",
  anomalies: "Anomaly detection", evaluation: "Evaluation lab", simulation: "Simulation lab",
  settings: "Settings", incident: "Incident details" };
let operatorToken = "";
let hosted = false;
let renderVersion = 0;

function node(tag, value, parent) {
  const element = document.createElement(tag);
  if (value !== undefined) element.textContent = value;
  if (parent) parent.append(element);
  return element;
}
function section(root, title) {
  const panel = node("section", undefined, root);
  panel.className = "panel";
  node("h2", title, panel);
  return panel;
}
function link(root, label, href) {
  const anchor = node("a", label, root);
  anchor.href = href;
  return anchor;
}
function table(root, columns, rows, empty = "No records yet.") {
  if (!rows.length) {
    node("p", empty, root).className = "muted";
    return;
  }
  const wrapper = node("div", undefined, root);
  wrapper.className = "scroll";
  const grid = node("table", undefined, wrapper);
  const heading = node("tr", undefined, node("thead", undefined, grid));
  for (const label of columns) node("th", label, heading).scope = "col";
  const body = node("tbody", undefined, grid);
  for (const row of rows) {
    const tr = node("tr", undefined, body);
    for (const value of row) {
      const td = node("td", undefined, tr);
      if (value instanceof Node) td.append(value);
      else td.textContent = value ?? "—";
    }
  }
}
async function api(path, payload) {
  if (payload !== undefined && !operatorToken && !hosted) throw new Error("Enter the operator token in Settings first.");
  const response = await fetch("/api/" + path, payload === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json", ...(hosted ? {} : { Authorization: "Bearer " + operatorToken }) },
    body: JSON.stringify(payload)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function action(parent, label, callback, primary = false) {
  const button = node("button", label, parent);
  button.type = "button";
  if (primary) button.className = "primary";
  button.addEventListener("click", async () => {
    button.disabled = true;
    notice.textContent = "";
    try {
      const message = await callback();
      await render(false);
      notice.textContent = message;
    } catch (error) {
      notice.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
  return button;
}

const timestamp = (value) => new Date(value).toLocaleString();
const percent = (value) => value == null ? "—" : (value * 100).toFixed(1) + "%";
const latency = (value) => value == null ? "—" : value.toFixed(1) + " ms";

function chart(root, entries) {
  const values = [...entries].reverse().map(item => item.sample.latency_ms).filter(Number.isFinite);
  if (values.length < 2) {
    node("p", "At least two latency measurements are needed to chart a trend.", root);
    return;
  }
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "chart");
  svg.setAttribute("viewBox", "0 0 600 150");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Latency trend across " + values.length + " observations");
  const max = Math.max(...values, 1);
  const line = document.createElementNS(ns, "polyline");
  line.setAttribute("class", "series");
  line.setAttribute("points", values.map((value, index) =>
    (index * 600 / (values.length - 1)) + "," + (145 - 140 * value / max)).join(" "));
  svg.append(line);
  root.append(svg);
  node("p", "Latest " + latency(values.at(-1)) + " · Peak " + latency(max), root).className = "muted";
}
function incidentRows(items) {
  return items.map(item => [link(null, "#" + item.id, "#incident/" + item.id),
    item.service, item.severity, item.status, timestamp(item.created)]);
}
function signals(root, entries) {
  table(root, ["Time", "Service", "Origin", "Latency", "Error rate", "Message"],
    entries.map(entry => [timestamp(entry.created), entry.service, entry.source,
      latency(entry.sample.latency_ms), percent(entry.sample.error_rate), entry.message]));
}
async function overview(root) {
  const [stats, signalsList] = await Promise.all([api("overview"), api("telemetry?limit=40")]);
  const summary = node("div", undefined, root);
  summary.className = "summary";
  const observed = Object.values(stats.services).filter(service => service.latest).length;
  for (const [label, value] of Object.entries({ "Services reporting": observed,
    "Active incidents": stats.active, "Anomalous windows": stats.anomalies, "Recorded windows": stats.events })) {
    const item = node("div", undefined, summary);
    node("strong", value, item);
    node("span", label, item);
  }
  const trend = section(root, "Request latency by observation");
  node("p", "Recent windows across all monitored services. Check origin in the activity table.", trend).className = "muted";
  chart(trend, signalsList);
  signals(section(root, "Recent telemetry"), signalsList);
}
async function services(root) {
  const stats = await api("overview");
  table(section(root, "Service health"), ["Service", "Latest signal", "Dependencies", "Latency", "Error rate", "Origin"],
    Object.entries(stats.services).map(([name, info]) => [name,
      info.latest ? (info.latest.incident_id ? "Anomalous" : "Normal") : "No data",
      info.dependencies.join(", ") || "None", latency(info.latest?.sample.latency_ms),
      percent(info.latest?.sample.error_rate), info.latest?.source]));
  for (const name of Object.keys(stats.services)) {
    chart(section(root, name + " · recent latency"), await api("telemetry?limit=30&service=" + name));
  }
}
async function incidents(root) {
  const items = await api("incidents");
  const panel = section(root, "Incident history");
  const label = node("label", "Search incidents", panel);
  const input = node("input", undefined, label);
  input.type = "search";
  const statusLabel = node("label", "Status", panel);
  const status = node("select", undefined, statusLabel);
  for (const name of ["All", "Detected", "Investigating", "Awaiting Review", "Resolved", "Failed"]) {
    node("option", name, status);
  }
  const results = node("div", undefined, panel);
  const update = () => {
    const query = input.value.trim().toLowerCase();
    const filtered = items.filter(item => (status.value === "All" || status.value === item.status)
      && [item.id, item.service, item.severity, item.status].join(" ").toLowerCase().includes(query));
    results.replaceChildren();
    table(results, ["Incident", "Service", "Severity", "Status", "Detected"], incidentRows(filtered));
  };
  input.addEventListener("input", update);
  status.addEventListener("change", update);
  update();
}
async function incident(root, id) {
  if (!/^\d{1,12}$/.test(id ?? "")) throw new Error("Invalid incident ID");
  const [record, entries] = await Promise.all([api("incidents/" + id), api("telemetry?incident=" + id)]);
  node("p", "#" + id + " · " + record.service + " · " + record.severity + " · " + record.status, root);
  const controls = node("div", undefined, root);
  controls.className = "actions";
  if (record.status !== "Resolved" && record.status !== "Investigating") {
    action(controls, "Run investigation", async () => {
      await api("incidents/" + id + "/investigate", {});
      return "Investigation finished.";
    });
  }
  if (["Awaiting Review", "Failed", "Resolved"].includes(record.status)) {
    const transition = record.status === "Resolved" ? "reopen" : "resolve";
    action(controls, transition === "resolve" ? "Resolve incident" : "Reopen incident", async () => {
      const updated = await api("incidents/" + id + "/review", { action: transition });
      return updated.status;
    }, true);
  }
  const report = record.findings;
  const findings = section(root, "Investigation workspace");
  node("p", report ? report.mode + " · " + report.certainty : "This incident has no findings yet.", findings);
  if (report?.error) node("p", "Investigation error · " + report.error, findings).className = "error";
  if (report?.summary) node("p", report.summary + " · " + report.elapsed_ms + " ms", findings);
  if (report?.dependencies?.length) node("p", "Dependencies · " + report.dependencies.join(", "), findings);
  for (const candidate of report?.candidates ?? []) {
    node("h3", candidate.title, findings);
    node("p", candidate.action, findings);
    node("code", candidate.source, findings);
  }
  if (report?.verification) node("p", report.verification.join(" "), findings);
  if (report?.limitations) node("p", report.limitations.join(" "), findings).className = "muted";
  if (report?.patch) {
    const patch = section(root, "Fix validation");
    node("p", report.patch.explanation, patch);
    node("p", report.patch.side_effects, patch).className = "muted";
    node("pre", report.patch.diff, patch);
    if (report.patch.verification) {
      node("p", "Verification · " + report.patch.verification.status, patch);
      node("pre", report.patch.verification.output, patch);
    }
    const configuration = await api("settings");
    if (configuration.isolated_execution !== "Available") {
      node("p", "Isolated execution requires Docker and a locally built sentinelai-local image.", patch);
    } else if (record.status === "Awaiting Review" && report.patch.diff) {
      action(patch, "Approve and run isolated check", async () => {
        const result = await api("incidents/" + id + "/validate-patch", { approved: true });
        return "Verification · " + result.status;
      }, true);
    }
  }
  chart(section(root, "Incident latency"), entries);
  signals(section(root, "Supporting logs"), entries);
  table(section(root, "Timeline"), ["Time", "Event"],
    record.timeline.map(item => [timestamp(item.created), item.event]));
}
async function anomalies(root) {
  const [info, rows] = await Promise.all([api("model"), api("anomalies")]);
  const panel = section(root, "Detector configuration");
  node("p", "Isolation Forest trained on " + info.training_rows + " synthetic windows. A robust median-deviation score provides a second signal.", panel);
  node("p", "Thresholds · Forest " + info.forest_threshold + " · Robust " + info.robust_threshold, panel);
  table(section(root, "Observed anomalies"), ["Time", "Service", "Origin", "Forest score", "Robust score", "Incident"],
    rows.map(item => [timestamp(item.created), item.service, item.source,
      item.scores.isolation_forest.toFixed(3), item.scores.robust.toFixed(2),
      link(null, "#" + item.incident_id, "#incident/" + item.incident_id)]));
}
async function evaluation(root) {
  const report = await api("evaluation");
  if (!report) {
    node("p", "Run python -m sentinel evaluate against this data directory to load results.", root);
    return;
  }
  node("p", report.dataset + " · " + report.windows + " windows · " + report.anomalous_events + " anomalous observations", root);
  table(section(root, "Detection comparison"), ["Model", "Precision", "Recall", "F1", "False positives"],
    Object.entries(report.detection).map(([name, result]) =>
      [name, percent(result.precision), percent(result.recall), result.f1.toFixed(3), percent(result.false_positive_rate)]));
  table(section(root, "Retrieval benchmark"), ["Metric", "Result"],
    Object.entries(report.retrieval).map(([name, value]) => [name.replaceAll("_", " "), value.toFixed(3)]));
}
async function simulation(root) {
  const settingsData = await api("settings");
  if (!settingsData.demo_enabled) {
    node("p", "Restart with the --demo flag to enable simulation controls.", root);
    return;
  }
  node("p", "Generate labeled synthetic signals. Each fault lasts only for the requested batch.", root);
  const panel = section(root, "Workload");
  const form = node("form", undefined, panel);
  form.addEventListener("submit", event => event.preventDefault());
  const picker = node("select", undefined, node("label", "Scenario", form));
  node("option", "Normal traffic", picker).value = "";
  for (const name of settingsData.scenario_ids) node("option", name, picker);
  const count = node("input", undefined, node("label", "Windows", form));
  count.type = "number";
  count.min = 1;
  count.max = 40;
  count.value = 5;
  action(form, "Run simulation", async () => {
    if (!form.reportValidity()) throw new Error("Enter a window count between 1 and 40.");
    const result = await api("simulate", { count: Number(count.value), scenario: picker.value || null });
    return result.events + " events recorded. " + result.incidents.length + " incidents associated.";
  }, true);
  action(form, "Reset demo telemetry", async () => {
    await api("reset", {});
    return "Synthetic telemetry cleared.";
  });
  link(panel, "Open incident history", "#incidents");
}
async function settings(root) {
  const data = await api("settings");
  if (!data.hosted) showOperatorSettings(root);
  table(section(root, "Runtime"), ["Setting", "Value"], [
    ["Storage", data.storage], ["Investigation", data.investigation], ["Demo mode", data.demo_enabled ? "Enabled" : "Disabled"],
    ["Isolated patch execution", data.isolated_execution]]);
}
function showOperatorSettings(root) {
  const panel = section(root, "Operator access");
  node("p", "Use the token printed at startup or supplied in SENTINEL_TOKEN. It is kept in memory for this tab.", panel);
  const form = node("form", undefined, panel);
  const input = node("input", undefined, node("label", "Operator token", form));
  input.type = "password";
  input.required = true;
  input.autocomplete = "off";
  const save = node("button", "Save for this tab", form);
  save.type = "submit";
  form.addEventListener("submit", event => {
    event.preventDefault();
    operatorToken = input.value.trim();
    input.value = "";
    notice.textContent = "Operator token saved for this tab.";
  });

}
const pages = { overview, services, incidents, incident, anomalies, evaluation, simulation, settings };
async function render(clearNotice = true) {
  const version = ++renderVersion;
  const [requested, id] = location.hash.slice(1).split("/");
  const name = Object.hasOwn(pages, requested) ? requested : "overview";
  if (clearNotice) notice.textContent = "";
  for (const anchor of document.querySelectorAll("nav a")) {
    if (anchor.hash === "#" + (name === "incident" ? "incidents" : name)) anchor.setAttribute("aria-current", "page");
    else anchor.removeAttribute("aria-current");
  }
  document.querySelector("#breadcrumb").textContent = titles[name];
  const view = document.createElement("div");
  node("h1", titles[name], view);
  const loading = node("p", "Loading…");
  loading.setAttribute("role", "status");
  main.replaceChildren(loading);
  try {
    hosted = (await api("settings")).hosted;
    await pages[name](view, id);
  } catch (error) {
    node("p", error.message, view).className = "error";
  }
  if (version === renderVersion) main.replaceChildren(view);
}

window.addEventListener("hashchange", () => render());
document.querySelector("#refresh").addEventListener("click", () => render());
render();
