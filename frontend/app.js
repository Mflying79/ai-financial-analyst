/**
 * AI Financial Analyst — Frontend Logic
 *
 * Handles file upload, calls the FastAPI backend, and renders
 * analysis results in the dashboard UI.
 */

let selectedFile  = null;
let currentReportId = null;
let currentReportText = "";

// ── File Handling ──────────────────────────────────────────────────────────

function handleDrop(event) {
  event.preventDefault();
  document.getElementById("drop-zone").classList.remove("drag-over");
  const file = event.dataTransfer.files[0];
  if (file) setFile(file);
}

function handleFileSelect(input) {
  if (input.files[0]) setFile(input.files[0]);
}

function setFile(file) {
  const allowed = [".pdf", ".txt", ".xbrl", ".xml"];
  const ext = "." + file.name.split(".").pop().toLowerCase();
  if (!allowed.includes(ext)) {
    showUploadError(`Unsupported file type '${ext}'. Please upload: ${allowed.join(", ")}`);
    return;
  }
  selectedFile = file;
  document.getElementById("file-name-label").textContent = `${file.name} (${formatBytes(file.size)})`;
  document.getElementById("file-info").classList.remove("hidden");
  document.getElementById("upload-error").classList.add("hidden");
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function showUploadError(msg) {
  const el = document.getElementById("upload-error");
  el.textContent = msg;
  el.classList.remove("hidden");
}

// ── Analysis ──────────────────────────────────────────────────────────────

async function analyzeReport() {
  if (!selectedFile) return;

  setLoading(true);
  document.getElementById("upload-error").classList.add("hidden");

  const formData = new FormData();
  formData.append("file", selectedFile);

  try {
    const resp = await fetch("/api/analyze", { method: "POST", body: formData });
    const data = await resp.json();

    if (!resp.ok) {
      showUploadError(data.detail || "Analysis failed. Please try again.");
      return;
    }

    currentReportId = data.report_id;
    renderResults(data);

  } catch (err) {
    showUploadError("Network error: " + err.message);
  } finally {
    setLoading(false);
  }
}

function renderResults(data) {
  // Entity banner
  const entity = data.extracted_figures.entity_name || "Unknown Entity";
  const period = data.extracted_figures.reporting_period || "";
  const currency = data.extracted_figures.currency || "";
  document.getElementById("entity-banner").innerHTML =
    `<strong>${entity}</strong>&nbsp;&nbsp;|&nbsp;&nbsp;Period: ${period || "—"}&nbsp;&nbsp;|&nbsp;&nbsp;Currency: ${currency || "—"}&nbsp;&nbsp;|&nbsp;&nbsp;File: ${data.file_name}`;

  // Summary
  const summaryList = document.getElementById("summary-list");
  summaryList.innerHTML = "";
  (data.summary || ["No summary available."]).forEach(bullet => {
    const li = document.createElement("li");
    li.textContent = bullet;
    summaryList.appendChild(li);
  });

  // Key Figures
  const tbody = document.getElementById("figures-tbody");
  tbody.innerHTML = "";
  const figs = data.extracted_figures;
  const figRows = [
    ["Total Assets",          figs.total_assets,         "monetary"],
    ["Total Liabilities",     figs.total_liabilities,    "monetary"],
    ["Total Equity",          figs.total_equity,         "monetary"],
    ["Net Interest Income",   figs.net_interest_income,  "monetary"],
    ["Net Profit",            figs.net_profit,           "monetary"],
    ["CET1 Ratio",            figs.cet1_ratio,           "percent"],
    ["LCR",                   figs.lcr,                  "percent"],
    ["NSFR",                  figs.nsfr,                 "percent"],
  ];
  const otherFigs = Object.entries(figs.other_figures || {});
  figRows.forEach(([label, value, type]) => {
    if (value == null) return;
    const tr = document.createElement("tr");
    const formatted = type === "percent"
      ? `${value.toFixed(2)}%`
      : formatNumber(value, currency);
    const cls = value < 0 ? "val-negative" : "val-positive";
    tr.innerHTML = `<td>${label}</td><td class="${cls}">${formatted}</td>`;
    tbody.appendChild(tr);
  });
  otherFigs.forEach(([key, val]) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${key}</td><td class="val-neutral">${val}</td>`;
    tbody.appendChild(tr);
  });

  // Anomalies
  const anomaliesList = document.getElementById("anomalies-list");
  anomaliesList.innerHTML = "";
  const errors = (data.anomalies || []).filter(a => a.severity === "ERROR").length;
  document.getElementById("anomaly-count").textContent = errors > 0 ? errors : "";
  document.getElementById("anomaly-count").style.display = errors > 0 ? "inline" : "none";

  if (!data.anomalies || data.anomalies.length === 0) {
    anomaliesList.innerHTML = `<p style="color:var(--green);padding:12px 0;">&#10003; No anomalies detected. Report appears consistent.</p>`;
  } else {
    data.anomalies.forEach(a => {
      const div = document.createElement("div");
      const sev = a.severity.toLowerCase();
      div.className = `anomaly-card ${sev}`;
      div.innerHTML = `
        <span class="sev-badge ${sev}">${a.severity}</span>
        <div class="anomaly-body">
          <h4>${a.category}</h4>
          <p>${a.description}</p>
          ${a.recommendation ? `<p style="margin-top:4px;color:var(--muted);">&#128161; ${a.recommendation}</p>` : ""}
        </div>`;
      anomaliesList.appendChild(div);
    });
  }

  // Show results & Q&A
  document.getElementById("results-section").classList.remove("hidden");
  document.getElementById("qa-section").classList.remove("hidden");
  switchTab("summary");

  // Scroll to results
  document.getElementById("results-section").scrollIntoView({ behavior: "smooth" });
}

function formatNumber(value, currency) {
  if (value == null) return "—";
  const sym = currency === "USD" ? "$" : currency === "GBP" ? "£" : "€";
  if (Math.abs(value) >= 1e9)
    return sym + (value / 1e9).toFixed(2) + "B";
  if (Math.abs(value) >= 1e6)
    return sym + (value / 1e6).toFixed(2) + "M";
  if (Math.abs(value) >= 1e3)
    return sym + (value / 1e3).toFixed(2) + "K";
  return sym + value.toFixed(2);
}

// ── Tabs ──────────────────────────────────────────────────────────────────

function switchTab(name) {
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".tab-content").forEach(t => t.classList.add("hidden"));

  const tabMap = { summary: 0, figures: 1, anomalies: 2 };
  document.querySelectorAll(".tab")[tabMap[name]].classList.add("active");
  document.getElementById(`tab-${name}`).classList.remove("hidden");
}

// ── Q&A ───────────────────────────────────────────────────────────────────

async function askQuestion() {
  const input = document.getElementById("question-input");
  const question = input.value.trim();
  if (!question || !currentReportId) return;

  const loadingEl = document.getElementById("qa-loading");
  const answerEl  = document.getElementById("qa-answer");

  loadingEl.classList.remove("hidden");
  answerEl.classList.add("hidden");

  try {
    const resp = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ report_id: currentReportId, question }),
    });
    const data = await resp.json();

    answerEl.innerHTML = `
      <p style="color:var(--accent);font-size:.8rem;margin-bottom:8px;text-transform:uppercase;letter-spacing:.5px;">
        Q: ${escapeHtml(question)}
      </p>
      <p>${escapeHtml(data.answer || data.detail || "No answer returned.")}</p>`;
    answerEl.classList.remove("hidden");
    input.value = "";
  } catch (err) {
    answerEl.innerHTML = `<p style="color:var(--red);">Error: ${err.message}</p>`;
    answerEl.classList.remove("hidden");
  } finally {
    loadingEl.classList.add("hidden");
  }
}

// ── Utilities ─────────────────────────────────────────────────────────────

function setLoading(show) {
  document.getElementById("loading-overlay").classList.toggle("hidden", !show);
}

function escapeHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
