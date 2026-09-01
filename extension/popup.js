// Local API base URL (must match the running FastAPI server).
const API_BASE = "http://localhost:8000";

const inputEl = document.getElementById("input");
const grabBtn = document.getElementById("grabBtn");
const detectBtn = document.getElementById("detectBtn");
const humanizeBtn = document.getElementById("humanizeBtn");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");

function showStatus(msg, isError = false) {
  statusEl.hidden = false;
  statusEl.textContent = msg;
  statusEl.className = "status" + (isError ? " error" : "");
}

async function api(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API returned ${res.status}`);
  return res.json();
}

function renderDetect(data) {
  const color = data.score < 40 ? "#2e9e44" : data.score <= 70 ? "#d89b1b" : "#d64545";
  resultEl.hidden = false;
  resultEl.innerHTML = "";
  const h = document.createElement("h3");
  h.textContent = "Detection Result";
  const score = document.createElement("div");
  score.className = "score";
  score.style.color = color;
  score.textContent = data.score + "/100 — " + data.verdict;

  const flagged = document.createElement("h3");
  flagged.style.clear = "both";
  flagged.textContent = "Flagged phrases";
  const ul = document.createElement("ul");
  if (!data.flagged_phrases || data.flagged_phrases.length === 0) {
    ul.innerHTML = "<li>None</li>";
  } else {
    data.flagged_phrases.forEach((fp) => {
      const li = document.createElement("li");
      li.textContent = `"${fp.phrase}" (x${fp.count})`;
      ul.appendChild(li);
    });
  }
  resultEl.append(h, score, flagged, ul);
}

function renderHumanize(data) {
  resultEl.hidden = false;
  resultEl.innerHTML = "";
  const h = document.createElement("h3");
  h.textContent = `Humanized (score ${data.score_before} -> ${data.score_after})`;
  const pre = document.createElement("pre");
  pre.textContent = data.result;
  resultEl.append(h, pre);
}

async function runDetect() {
  const text = inputEl.value.trim();
  if (!text) return showStatus("Please enter text.", true);
  showStatus("Detecting...");
  setBusy(true);
  try {
    renderDetect(await api("/detect", { text }));
    statusEl.hidden = true;
  } catch (e) {
    showStatus("Cannot reach API at " + API_BASE + ". Is uvicorn running?", true);
  } finally {
    setBusy(false);
  }
}

async function runHumanize() {
  const text = inputEl.value.trim();
  if (!text) return showStatus("Please enter text.", true);
  showStatus("Humanizing...");
  setBusy(true);
  try {
    renderHumanize(await api("/humanize", { text, contraction_rate: 0.7 }));
    statusEl.hidden = true;
  } catch (e) {
    showStatus("Cannot reach API at " + API_BASE + ". Is uvicorn running?", true);
  } finally {
    setBusy(false);
  }
}

function setBusy(b) {
  detectBtn.disabled = humanizeBtn.disabled = grabBtn.disabled = b;
}

grabBtn.addEventListener("click", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || tab.id === undefined) return showStatus("No active tab.", true);
  showStatus("Grabbing selection...");
  try {
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => window.getSelection().toString(),
    });
    const sel = (results && results[0] && results[0].result) || "";
    if (!sel.trim()) return showStatus("No text selected on the page.", true);
    inputEl.value = sel;
    statusEl.hidden = true;
  } catch (e) {
    showStatus("Could not read the page selection: " + e.message, true);
  }
});

detectBtn.addEventListener("click", runDetect);
humanizeBtn.addEventListener("click", runHumanize);
