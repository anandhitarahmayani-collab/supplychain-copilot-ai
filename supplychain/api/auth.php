<?php
/**
 * api/auth.php
 * ============================================================
 * Endpoint autentikasi (versi sederhana, pakai PHP session).
 *
 * POST /api/auth.php?action=login
 *   body: { "email": "...", "password": "..." }
 *   -> data user (session cookie otomatis di-set oleh PHP)
 *
 * POST /api/auth.php?action=logout
 *   -> hapus session
 *
 * GET  /api/auth.php?action=me
 *   -> data user yang sedang login (untuk cek sesi valid saat reload halaman)
 * ============================================================
 */

require_once __DIR__ . '/../config/database.php';
require_once __DIR__ . '/Response.php';
require_once __DIR__ . '/AuthHelper.php';

header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Credentials: true');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(204);
    exit;
}

$pdo = getKoneksi();
$auth = new Auth($pdo);

$action = $_GET['action'] ?? '';
$method = $_SERVER['REQUEST_METHOD'];

switch (true) {

    case $method === 'POST' && $action === 'login':
        $body = json_decode(file_get_contents('php://input'), true) ?? [];
        $email = trim($body['email'] ?? '');
        $password = (string) ($body['password'] ?? '');

        if ($email === '' || $password === '') {
            Response::error('Email dan password wajib diisi.', 422);
        }

        $result = $auth->login($email, $password);
        if (!$result) {
            Response::error('Email atau password salah.', 401);
        }

        Response::success($result, 'Login berhasil.');
        break;

    case $method === 'POST' && $action === 'logout':
        $auth->logout();
        Response::success(null, 'Logout berhasil.');
        break;

    case $method === 'GET' && $action === 'me':
        $user = $auth->requireAuth();
        Response::success($user, 'Sesi aktif.');
        break;

    default:
        Response::error('Aksi tidak dikenali. Gunakan action=login, logout, atau me.', 404);
}
