// Single configurable constant for the API base URL.
const API_BASE = "http://localhost:8000";

const inputEl = document.getElementById("input");
const detectBtn = document.getElementById("detectBtn");
const humanizeBtn = document.getElementById("humanizeBtn");
const statusEl = document.getElementById("status");
const detectSection = document.getElementById("detectSection");
const humanizeSection = document.getElementById("humanizeSection");

async function api(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(`API returned ${res.status}`);
  }
  return res.json();
}

function showStatus(msg, isError = false) {
  statusEl.hidden = false;
  statusEl.textContent = msg;
  statusEl.className = "status" + (isError ? " error" : "");
}

function colorFor(score) {
  if (score < 40) return "#2e9e44";
  if (score <= 70) return "#d89b1b";
  return "#d64545";
}

function renderDetect(data) {
  detectSection.hidden = false;
  document.getElementById("scoreValue").textContent = data.score + "/100";
  document.getElementById("scoreValue").style.color = colorFor(data.score);
  const verdict = document.getElementById("verdict");
  verdict.textContent = data.verdict;
  verdict.style.color = colorFor(data.score);

  const fill = document.getElementById("scoreFill");
  fill.style.width = data.score + "%";
  fill.style.background = colorFor(data.score);

  const flagged = document.getElementById("flaggedList");
  flagged.innerHTML = "";
  if (!data.flagged_phrases || data.flagged_phrases.length === 0) {
    flagged.innerHTML = "<li>No stock phrases flagged.</li>";
  } else {
    data.flagged_phrases.forEach((fp) => {
      const li = document.createElement("li");
      li.textContent = `"${fp.phrase}" (x${fp.count})`;
      flagged.appendChild(li);
    });
  }

  const signals = document.getElementById("signalList");
  signals.innerHTML = "";
  Object.entries(data.signals || {}).forEach(([k, v]) => {
    const li = document.createElement("li");
    li.textContent = `${k}: ${v}`;
    signals.appendChild(li);
  });
}

function renderHumanize(data) {
  humanizeSection.hidden = false;
  document.getElementById("beforeScore").textContent = data.score_before + "/100";
  document.getElementById("afterScore").textContent = data.score_after + "/100";
  document.getElementById("humanizedOutput").textContent = data.result;
}

async function runDetect() {
  const text = inputEl.value.trim();
  if (!text) return showStatus("Please enter some text.", true);
  showStatus("Detecting...");
  detectBtn.disabled = humanizeBtn.disabled = true;
  try {
    const data = await api("/detect", { text });
    renderDetect(data);
    statusEl.hidden = true;
  } catch (e) {
    showStatus("Could not reach the API. Is it running on " + API_BASE + "?", true);
  } finally {
    detectBtn.disabled = humanizeBtn.disabled = false;
  }
}

async function runHumanize() {
  const text = inputEl.value.trim();
  if (!text) return showStatus("Please enter some text.", true);
  showStatus("Humanizing...");
  detectBtn.disabled = humanizeBtn.disabled = true;
  try {
    const data = await api("/humanize", { text, contraction_rate: 0.7 });
    renderHumanize(data);
    statusEl.hidden = true;
  } catch (e) {
    showStatus("Could not reach the API. Is it running on " + API_BASE + "?", true);
  } finally {
    detectBtn.disabled = humanizeBtn.disabled = false;
  }
}

detectBtn.addEventListener("click", runDetect);
humanizeBtn.addEventListener("click", runHumanize);
