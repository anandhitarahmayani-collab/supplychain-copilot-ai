/* =========================================================
   API Layer — komunikasi ke backend PHP.
   Disederhanakan: cuma fungsi yang dipakai halaman AI Copilot
   (satu-satunya halaman utama). Autentikasi pakai session cookie
   (credentials: "include"), bukan token manual lagi.
   ========================================================= */

async function apiRequestFull(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include", // WAJIB: biar cookie sesi ikut terkirim
  });

  if (res.status === 401) {
    // Sesi habis / belum login -> paksa login ulang
    window.location.href = "login.php";
    throw new Error("Sesi berakhir, silakan login ulang.");
  }

  const json = await res.json();
  if (!json.success) {
    throw new Error(json.message || `Gagal memuat data dari ${path}`);
  }
  return json; // { success, message, data }
}

async function apiRequest(path, options = {}) {
  const json = await apiRequestFull(path, options);
  return json.data;
}

function apiGet(path) {
  return apiRequest(path, { method: "GET" });
}

function apiPost(path, body) {
  return apiRequest(path, { method: "POST", body: JSON.stringify(body) });
}

/* ---------------------------------------------------------
   AI COPILOT
   --------------------------------------------------------- */

/** Laporan AI lengkap untuk 1 shipment spesifik (dipanggil saat user ketik ID shipment). */
async function fetchAiSummary(shipmentId) {
  return apiGet(`/ai_summary.php?shipment_id=${encodeURIComponent(shipmentId)}`);
}

/**
 * Pertanyaan bebas berbahasa natural (diteruskan ke AI Copilot Python
 * lewat tool calling + model ML). filters/groupBy dipakai untuk beberapa
 * quick-action chip di UI, boleh dikosongkan untuk pertanyaan bebas murni.
 */
async function askAiCopilot(question, filters = null, groupBy = null) {
  return apiPost("/ai_summary.php", {
    question,
    filters: filters || undefined,
    group_by: groupBy || undefined,
  });
}

window.SCApi = {
  fetchAiSummary,
  askAiCopilot,
};
