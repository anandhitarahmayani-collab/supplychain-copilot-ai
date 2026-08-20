/* =========================================================
   Auth Helper — versi sederhana.
   Login pakai PHP session (cookie), BUKAN token yang disimpan manual
   di localStorage lagi. Browser otomatis kirim cookie di tiap request,
   jadi file ini jauh lebih pendek dari versi sebelumnya.
   ========================================================= */

// Path relatif dari folder pages/ ke folder api/ (sibling folder di root project).
const API_BASE_URL = "../api";

/**
 * Login ke POST /api/auth.php?action=login.
 * Session cookie otomatis di-set oleh PHP kalau berhasil.
 */
async function login(email, password) {
  const res = await fetch(`${API_BASE_URL}/auth.php?action=login`, {
    method: "POST",
    credentials: "include", // WAJIB: biar cookie sesi ikut terkirim & tersimpan
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  const json = await res.json();
  if (!res.ok || !json.success) {
    throw new Error(json.message || "Login gagal, cek kembali email/password.");
  }
  return json.data;
}

/**
 * Logout ke POST /api/auth.php?action=logout, lalu redirect ke halaman login.
 */
async function logout() {
  try {
    await fetch(`${API_BASE_URL}/auth.php?action=logout`, {
      method: "POST",
      credentials: "include",
    });
  } catch (err) {
    console.warn("[auth] Gagal memberi tahu server saat logout:", err.message);
  } finally {
    window.location.href = "login.php";
  }
}

function handleLogout() {
  if (confirm("Yakin mau logout?")) {
    logout();
  }
}
