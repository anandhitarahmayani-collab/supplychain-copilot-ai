<?php
/**
 * pages/ai-copilot.php
 * Satu-satunya halaman utama aplikasi (alur interaksi inti: input
 * pertanyaan -> output AI). Dicek login di sisi server dulu (PHP
 * session) sebelum halaman dirender, biar lebih aman & sederhana.
 */
require_once __DIR__ . '/../config/database.php';
require_once __DIR__ . '/../api/AuthHelper.php';

$pdo = getKoneksi();
$auth = new Auth($pdo);
$currentUser = $auth->currentUser();
if (!$currentUser) {
    header('Location: login.php');
    exit;
}

$activePage = 'copilot';
?>
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AI Copilot — SupplyChain Copilot AI</title>
<link rel="stylesheet" href="../css/style.css" />
</head>
<body>
  <div class="app">
    <?php include __DIR__ . '/partials/sidebar.php'; ?>

    <main class="main">
      <!-- Topbar -->
      <div class="topbar">
        <div>
          <h1 class="page-title">AI Copilot</h1>
          <p class="page-subtitle">Tanyakan apa saja tentang supply chain Anda</p>
        </div>
      </div>

      <!-- Chat window -->
      <section class="card copilot-card">
        <div class="chat-scroll" id="chat-scroll"></div>

        <!-- Quick action chips (di atas input, selalu terlihat) -->
        <div class="chat-quickbar" id="chat-quickbar"></div>

        <!-- Input -->
        <form class="chat-input-bar" id="chat-form" autocomplete="off">
          <input
            type="text"
            id="chat-input"
            placeholder="Tanyakan sesuatu..."
            maxlength="300"
          />
          <button type="submit" class="chat-send-btn" id="chat-send-btn" aria-label="Kirim">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>
          </button>
        </form>
      </section>
    </main>
  </div>

  <script src="../js/auth.js"></script>
  <script src="../js/api.js"></script>
  <script src="../js/copilot.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/marked/9.1.2/marked.min.js"></script>
</body>
</html>
