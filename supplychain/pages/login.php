<?php
/**
 * pages/login.php
 * Halaman login. Kalau session sudah aktif, langsung redirect
 * ke ai-copilot.php (dicek di sisi server, lebih aman & sederhana
 * daripada cek token di localStorage lewat JS).
 */
require_once __DIR__ . '/../config/database.php';
require_once __DIR__ . '/../api/AuthHelper.php';

$pdo = getKoneksi();
$auth = new Auth($pdo);
if ($auth->currentUser()) {
    header('Location: ai-copilot.php');
    exit;
}
?>
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Login — SupplyChain Copilot AI</title>
<link rel="stylesheet" href="../css/style.css" />
</head>
<body class="login-body">
  <div class="login-wrap">
    <div class="login-card">
      <div class="login-logo">
        <div class="sidebar-logo-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5M12 13v8"/></svg>
        </div>
        <div class="login-logo-text">SupplyChain<br/>Copilot AI</div>
      </div>

      <p class="login-title">Masuk ke akun kamu</p>
      <p class="card-subtitle" style="margin-bottom:20px;">Khusus untuk Supply Manager.</p>

      <form id="login-form">
        <label class="login-label" for="email">Email</label>
        <input class="login-input" type="email" id="email" name="email" placeholder="nama@perusahaan.com" required autocomplete="username" />

        <label class="login-label" for="password">Password</label>
        <input class="login-input" type="password" id="password" name="password" placeholder="••••••••" required autocomplete="current-password" />

        <p class="login-error" id="login-error" hidden></p>

        <button class="btn btn-primary login-submit" type="submit" id="login-submit">Masuk</button>
      </form>

      <p class="login-hint">
        Akun default (dev/testing): <code>manajer@supplychain.local</code> / <code>manajer123</code>
      </p>
    </div>
  </div>

  <script src="../js/auth.js"></script>
  <script>
    const form = document.getElementById("login-form");
    const errorEl = document.getElementById("login-error");
    const submitBtn = document.getElementById("login-submit");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errorEl.hidden = true;
      submitBtn.disabled = true;
      submitBtn.textContent = "Memproses…";

      const email = document.getElementById("email").value.trim();
      const password = document.getElementById("password").value;

      try {
        await login(email, password);
        window.location.href = "ai-copilot.php";
      } catch (err) {
        errorEl.textContent = err.message || "Login gagal.";
        errorEl.hidden = false;
        submitBtn.disabled = false;
        submitBtn.textContent = "Masuk";
      }
    });
  </script>
</body>
</html>
