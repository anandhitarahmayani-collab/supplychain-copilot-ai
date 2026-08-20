<?php
/**
 * Sidebar Partial
 * Disederhanakan: cuma ada 1 halaman utama (AI Copilot), jadi
 * navigasi tinggal 1 item + profil user yang login (dari session).
 * Include file ini dari halaman yang sudah punya $currentUser
 * (lihat pages/ai-copilot.php).
 */

$name = $currentUser['username'] ?? 'Supply Manager';
$words = preg_split('/\s+/', trim($name));
$initials = strtoupper(substr($words[0] ?? 'S', 0, 1) . substr($words[1] ?? '', 0, 1));
?>
<aside class="sidebar" id="sidebar">
  <div class="sidebar-logo">
    <div class="sidebar-logo-icon">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5M12 13v8"/></svg>
    </div>
    <div class="sidebar-logo-text">SupplyChain<br/>Copilot AI</div>
  </div>

  <nav class="sidebar-nav">
    <a class="sidebar-link active" href="ai-copilot.php">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="6" width="16" height="12" rx="3"/><path d="M9 11h.01M15 11h.01"/><path d="M9 15h6"/><path d="M12 3v3"/></svg>
      <span>AI Copilot</span>
    </a>
  </nav>

  <div class="sidebar-bottom">
    <div class="sidebar-profile" onclick="handleLogout()" title="Klik untuk logout">
      <div class="sidebar-avatar"><?= htmlspecialchars($initials) ?></div>
      <div class="sidebar-profile-info">
        <div class="sidebar-profile-name"><?= htmlspecialchars($name) ?></div>
        <div class="sidebar-profile-status">Online</div>
      </div>
    </div>
  </div>
</aside>
