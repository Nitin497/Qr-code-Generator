const form = document.getElementById("qrForm");
const kindInput = document.getElementById("kind");
const imageEl = document.getElementById("qrImage");
const emptyEl = document.getElementById("emptyPreview");
const toastEl = document.getElementById("toast");
let currentImage = null;
let currentPayload = "";

function toast(message) {
  toastEl.textContent = message;
  toastEl.classList.add("show");
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => toastEl.classList.remove("show"), 2600);
}
function setKind(kind) {
  kindInput.value = kind;
  document.querySelectorAll(".type-tab").forEach(b => b.classList.toggle("selected", b.dataset.kind === kind));
  document.querySelectorAll(".kind-fields").forEach(el => el.classList.add("hidden"));
  document.getElementById(`fields-${kind}`).classList.remove("hidden");
}
document.querySelectorAll(".type-tab").forEach(b => b.addEventListener("click", () => setKind(b.dataset.kind)));

["foreground", "background"].forEach(id => {
  document.getElementById(id).addEventListener("input", e => {
    document.getElementById(id === "foreground" ? "fgHex" : "bgHex").textContent = e.target.value.toUpperCase();
  });
});
document.getElementById("size").addEventListener("input", e => {
  document.getElementById("sizeValue").textContent = e.target.value;
});
document.getElementById("logo").addEventListener("change", e => {
  document.getElementById("logoName").textContent = e.target.files[0] ? `Selected: ${e.target.files[0].name}` : "";
});

form.addEventListener("submit", async e => {
  e.preventDefault();
  const button = form.querySelector(".generate-button");
  button.disabled = true;
  button.innerHTML = "<span>◌</span> Generating...";
  try {
    const response = await fetch("/api/generate", {method:"POST", body:new FormData(form)});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "QR generation failed.");
    currentImage = result.image;
    currentPayload = result.payload;
    imageEl.src = currentImage;
    imageEl.classList.remove("hidden");
    emptyEl.classList.add("hidden");
    document.getElementById("resultMeta").classList.remove("hidden");
    document.getElementById("payloadSummary").textContent = currentPayload;
    document.getElementById("downloadPng").disabled = false;
    document.getElementById("downloadSvg").disabled = false;
    addHistory(result.image, result.payload, kindInput.value);
    toast(result.message || "QR code ready!");
  } catch (err) {
    toast(err.message);
  } finally {
    button.disabled = false;
    button.innerHTML = "<span>✦</span> Generate QR code <b>→</b>";
  }
});

function downloadData(url, filename) {
  const a = document.createElement("a");
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
}
document.getElementById("downloadPng").addEventListener("click", () => {
  if (currentImage) downloadData(currentImage, "qr-studio-code.png");
});
document.getElementById("downloadSvg").addEventListener("click", async () => {
  if (!currentPayload) return;
  const data = new FormData(form);
  data.delete("logo"); // SVG export currently uses vector QR without an embedded logo.
  try {
    const response = await fetch("/api/download-svg", {method:"POST", body:data});
    if (!response.ok) {
      const err = await response.json(); throw new Error(err.error || "SVG export failed.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    downloadData(url, "qr-studio-code.svg");
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (err) { toast(err.message); }
});

const HISTORY_KEY = "qr-studio-history-v1";
function readHistory() {
  try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]"); } catch { return []; }
}
function addHistory(image, payload, kind) {
  const history = readHistory();
  history.unshift({image, payload, kind, date:new Date().toLocaleString()});
  localStorage.setItem(HISTORY_KEY, JSON.stringify(history.slice(0, 12)));
}
function renderHistory() {
  const list = document.getElementById("historyList");
  const history = readHistory();
  if (!history.length) { list.innerHTML = '<div class="history-empty">No QR codes generated yet. Your recent codes will appear here.</div>'; return; }
  list.innerHTML = "";
  history.forEach(item => {
    const row = document.createElement("div"); row.className = "history-item";
    const img = document.createElement("img"); img.className = "history-thumb"; img.src = item.image; img.alt = "QR";
    const copy = document.createElement("div"); copy.className = "history-copy";
    const title = document.createElement("b"); title.textContent = `${item.kind.toUpperCase()} · ${item.date}`;
    const desc = document.createElement("p"); desc.textContent = item.payload;
    const btn = document.createElement("button"); btn.textContent = "Download"; btn.addEventListener("click", () => downloadData(item.image, "qr-studio-history.png"));
    copy.append(title, desc); row.append(img, copy, btn); list.append(row);
  });
}
document.querySelectorAll(".nav-item").forEach(btn => btn.addEventListener("click", () => {
  const history = btn.dataset.view === "history";
  document.getElementById("generatorView").classList.toggle("hidden", history);
  document.getElementById("historyView").classList.toggle("hidden", !history);
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b === btn));
  if (history) renderHistory();
}));
document.getElementById("clearHistory").addEventListener("click", () => {
  localStorage.removeItem(HISTORY_KEY); renderHistory(); toast("History cleared.");
});
