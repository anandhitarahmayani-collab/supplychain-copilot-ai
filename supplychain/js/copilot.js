/* =========================================================
   AI Copilot — chat logic
   Menyambungkan chat UI ke:
     - GET  /api/ai_summary.php?shipment_id=...   (detail 1 shipment)
     - POST /api/ai_summary.php  { question }
       (pertanyaan bebas, diteruskan ke AI Copilot Python via tool calling)
   via window.SCApi (lihat js/api.js). Semua insight (causes /
   recommendations / summary_text) berasal dari AI asli
   (model ML + rule engine + Gemini), bukan teks statis.
   ========================================================= */

const AI_AVATAR_SVG = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="6" width="16" height="12" rx="3"/><path d="M9 11h.01M15 11h.01"/><path d="M9 15h6"/><path d="M12 3v3"/></svg>`;

const DEFAULT_QUICK_ACTIONS = [
  { label: "Rute mana yang risikonya paling tinggi?", action: "worst-routes" },
  { label: "Apa risiko terbesar hari ini?", action: "top-risk-today" },
  { label: "Ringkasan risiko keseluruhan", action: "overall-summary" },
];

let chatScrollEl, quickbarEl, formEl, inputEl, sendBtnEl;
let userInitials = "SM"; // fallback, sinkron dengan sidebar

/* ---------------------------------------------------------
   Riwayat chat: disimpan di localStorage, otomatis kadaluarsa
   setelah 24 jam. Jadi percakapan TETAP ADA walau pindah
   halaman (Dashboard -> Risk Center -> dst), tapi otomatis
   bersih lagi kalau udah lebih dari 24 jam ga dibuka.
   --------------------------------------------------------- */
const CHAT_HISTORY_KEY = "scw_ai_copilot_history";
const CHAT_HISTORY_TTL_MS = 24 * 60 * 60 * 1000; // 24 jam
let chatHistoryEntries = [];
let suppressHistorySave = false; // true pas lagi "memutar ulang" riwayat, biar ga tersimpan dobel

function saveChatHistory() {
  if (suppressHistorySave) return;
  try {
    localStorage.setItem(
      CHAT_HISTORY_KEY,
      JSON.stringify({ savedAt: Date.now(), messages: chatHistoryEntries })
    );
  } catch (err) {
    // localStorage penuh/diblokir browser -> abaikan, chat tetap jalan normal cuma ga kesimpen
  }
}

function loadChatHistory() {
  try {
    const raw = localStorage.getItem(CHAT_HISTORY_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    const isExpired = !parsed.savedAt || Date.now() - parsed.savedAt > CHAT_HISTORY_TTL_MS;
    if (isExpired) {
      localStorage.removeItem(CHAT_HISTORY_KEY);
      return null;
    }
    return parsed.messages || null;
  } catch (err) {
    return null;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Pengecekan login sekarang dilakukan di server (lihat pages/ai-copilot.php),
  // jadi kalau script ini jalan, artinya user sudah pasti login.

  chatScrollEl = document.getElementById("chat-scroll");
  quickbarEl = document.getElementById("chat-quickbar");
  formEl = document.getElementById("chat-form");
  inputEl = document.getElementById("chat-input");
  sendBtnEl = document.getElementById("chat-send-btn");

  renderQuickActions(DEFAULT_QUICK_ACTIONS);

  const previousMessages = loadChatHistory();
  if (previousMessages && previousMessages.length) {
    // ada riwayat yang masih berlaku (< 24 jam) -> tampilkan ulang, jangan tampilkan salam pembuka
    suppressHistorySave = true;
    previousMessages.forEach((entry) => {
      if (entry.type === "user") {
        renderUserMessage(entry.text);
      } else {
        renderAiMessage(entry.content);
      }
    });
    chatHistoryEntries = previousMessages;
    suppressHistorySave = false;
  } else {
    renderAiMessage({
      text: "Halo! Saya AI Copilot Supply Chain Anda. Tanyakan apa saja — misalnya performa rute pengiriman, risiko tertinggi hari ini, atau ketik ID shipment tertentu (contoh: SC-10000).",
    });
  }

  formEl.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = inputEl.value.trim();
    if (!text) return;
    inputEl.value = "";
    handleUserMessage(text);
  });
});

/* ---------------------------------------------------------
   Render helpers
   --------------------------------------------------------- */

function scrollToBottom() {
  chatScrollEl.scrollTop = chatScrollEl.scrollHeight;
}

function renderUserMessage(text) {
  const row = document.createElement("div");
  row.className = "chat-row from-user";
  row.innerHTML = `
    <div class="chat-avatar user">${escapeHtml(userInitials)}</div>
    <div class="chat-bubble user"><p class="chat-bubble-text"></p></div>
  `;
  row.querySelector(".chat-bubble-text").textContent = text;
  chatScrollEl.appendChild(row);
  scrollToBottom();

  if (!suppressHistorySave) {
    chatHistoryEntries.push({ type: "user", text });
    saveChatHistory();
  }
}

/**
 * content: {
 *   text: string,
 *   causes: [{factor, severity, description}],
 *   recommendations: string[],
 *   actions: [{label, action, payload}]   // chip aksi lanjutan di dalam bubble ini
 * }
 */
function renderAiMessage(content) {
  const row = document.createElement("div");
  row.className = "chat-row";

  const bubble = document.createElement("div");
  bubble.className = "chat-bubble ai";

  const textEl = document.createElement("p");
  textEl.className = "chat-bubble-text";
  textEl.innerHTML = marked.parse(content.text || "");
  bubble.appendChild(textEl);

  if (content.causes && content.causes.length) {
    const list = document.createElement("ul");
    list.className = "chat-insight-list";
    content.causes.forEach((c) => {
      const li = document.createElement("li");
      const severity = (c.severity || "low").toLowerCase();
      li.innerHTML = `<span class="dot ${severity}"></span><span></span>`;
      li.querySelector("span:last-child").textContent = c.description || `${c.factor}`;
      list.appendChild(li);
    });
    bubble.appendChild(list);
  }

  if (content.recommendations && content.recommendations.length) {
    const recBox = document.createElement("div");
    recBox.className = "chat-bubble-recs";
    recBox.textContent =
      content.recommendations.length === 1
        ? content.recommendations[0]
        : content.recommendations.map((r, i) => `${i + 1}. ${r}`).join(" ");
    bubble.appendChild(recBox);
  }

  if (content.actions && content.actions.length) {
    const actionsBox = document.createElement("div");
    actionsBox.className = "chat-inline-actions";
    content.actions.forEach((a) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chat-chip";
      btn.textContent = a.label;
      btn.addEventListener("click", () => runQuickAction(a.action, a.payload));
      actionsBox.appendChild(btn);
    });
    bubble.appendChild(actionsBox);
  }

  row.innerHTML = `<div class="chat-avatar ai">${AI_AVATAR_SVG}</div>`;
  row.appendChild(bubble);
  chatScrollEl.appendChild(row);
  scrollToBottom();

  if (!suppressHistorySave) {
    chatHistoryEntries.push({ type: "ai", content });
    saveChatHistory();
  }
}

function renderTypingIndicator() {
  const row = document.createElement("div");
  row.className = "chat-row";
  row.id = "chat-typing-row";
  row.innerHTML = `
    <div class="chat-avatar ai">${AI_AVATAR_SVG}</div>
    <div class="chat-bubble ai">
      <div class="chat-typing"><span></span><span></span><span></span></div>
    </div>
  `;
  chatScrollEl.appendChild(row);
  scrollToBottom();
}

function removeTypingIndicator() {
  const row = document.getElementById("chat-typing-row");
  if (row) row.remove();
}

function renderQuickActions(items) {
  quickbarEl.innerHTML = "";
  items.forEach((item) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chat-chip";
    btn.textContent = item.label;
    btn.addEventListener("click", () => runQuickAction(item.action, item.payload));
    quickbarEl.appendChild(btn);
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

/* ---------------------------------------------------------
   Intent handling
   --------------------------------------------------------- */

function setBusy(isBusy) {
  sendBtnEl.disabled = isBusy;
  inputEl.disabled = isBusy;
}

async function handleUserMessage(text) {
  renderUserMessage(text);
  setBusy(true);
  renderTypingIndicator();

  try {
    const intent = parseIntent(text);
    await runIntent(intent);
  } catch (err) {
    removeTypingIndicator();
    renderAiMessage({ text: `Maaf, terjadi kendala saat memproses pertanyaan ini: ${err.message}` });
  } finally {
    setBusy(false);
  }
}

async function runQuickAction(action, payload) {
  setBusy(true);
  renderTypingIndicator();
  try {
    await runIntent({ type: action, ...payload });
  } catch (err) {
    removeTypingIndicator();
    renderAiMessage({ text: `Maaf, terjadi kendala saat memproses permintaan ini: ${err.message}` });
  } finally {
    setBusy(false);
  }
}

/** Heuristik sederhana: shipment ID langsung, kata kunci rute/risiko, atau fallback ke query agregat bebas. */
function parseIntent(text) {
  const shipmentMatch = text.match(/SC-\d+/i);
  if (shipmentMatch) {
    return { type: "shipment", shipmentId: shipmentMatch[0].toUpperCase() };
  }

  const t = text.toLowerCase();
  if ((t.includes("rute") || t.includes("supplier")) && (t.includes("banding") || t.includes("terburuk") || t.includes("performa"))) {
    return { type: "worst-routes" };
  }
  if (t.includes("risiko terbesar") || t.includes("paling berisiko") || t.includes("risiko tertinggi hari ini")) {
    return { type: "top-risk-today" };
  }

  let filters = null;
  if (t.includes("risiko tinggi") || /\bhigh\b/.test(t)) filters = { Risk_Level: "HIGH" };
  else if (t.includes("risiko sedang") || /\bmedium\b/.test(t)) filters = { Risk_Level: "MEDIUM" };
  else if (t.includes("risiko rendah") || /\blow\b/.test(t)) filters = { Risk_Level: "LOW" };

  return { type: "aggregate", question: text, filters };
}

async function runIntent(intent) {
  switch (intent.type) {
    case "shipment":
      return handleShipmentIntent(intent.shipmentId);
    case "worst-routes":
      return handleWorstRoutesIntent();
    case "top-risk-today":
      return handleTopRiskTodayIntent();
    case "overall-summary":
      return handleAggregateIntent("Bagaimana ringkasan risiko supply chain secara keseluruhan?", null);
    case "aggregate":
    default:
      return handleAggregateIntent(intent.question, intent.filters);
  }
}

async function handleShipmentIntent(shipmentId) {
  try {
    const report = await window.SCApi.fetchAiSummary(shipmentId);
    removeTypingIndicator();
    renderAiMessage({
      text: report.summary_text,
      causes: report.causes,
      recommendations: report.recommendations,
    });
  } catch (err) {
    removeTypingIndicator();
    renderAiMessage({ text: `Shipment "${shipmentId}" tidak ditemukan di dataset. Coba periksa kembali ID-nya.` });
  }
}

async function handleWorstRoutesIntent() {
  return handleAggregateIntent("Rute mana yang risikonya paling tinggi saat ini?", null);
}

async function handleTopRiskTodayIntent() {
  return handleAggregateIntent("Shipment mana yang risikonya paling tinggi saat ini, dan kenapa?", null);
}

async function handleAggregateIntent(question, filters) {
  const result = await window.SCApi.askAiCopilot(question, filters);
  removeTypingIndicator();

  const causes = [];
  if (result.risk_level_distribution) {
    Object.entries(result.risk_level_distribution).forEach(([level, jumlah]) => {
      causes.push({
        severity: level === "HIGH" ? "high" : level === "MEDIUM" ? "medium" : "low",
        description: `${level}: ${jumlah} shipment`,
      });
    });
  }

  renderAiMessage({
    text: result.narrative,
    causes,
    actions: [
      { label: "Rute mana yang risikonya paling tinggi?", action: "worst-routes" },
      { label: "Apa risiko terbesar hari ini?", action: "top-risk-today" },
    ],
  });
}
