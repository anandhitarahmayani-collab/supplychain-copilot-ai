<?php
/**
 * config/database.php
 * ============================================================
 * Konfigurasi koneksi database MySQL/MariaDB memakai PDO.
 *
 * Mendukung 2 mode:
 * 1. Manual (XAMPP/Laragon) -> pakai nilai default di bawah,
 *    sesuaikan DB_PORT dengan environment lokal masing-masing.
 * 2. Docker Compose -> otomatis kebaca dari environment variable
 *    yang di-set di docker-compose.yml (DB_HOST=db, dst),
 *    TIDAK perlu edit file ini.
 * ============================================================
 */

define('DB_HOST', getenv('DB_HOST') ?: 'localhost');
define('DB_PORT', getenv('DB_PORT') ?: '3306');
define('DB_NAME', getenv('DB_NAME') ?: 'supplychain');
define('DB_USER', getenv('DB_USER') ?: 'root');
define('DB_PASS', getenv('DB_PASS') ?: '');

function getKoneksi() {
    static $pdo = null;

    if ($pdo === null) {
        try {
            $dsn = "mysql:host=" . DB_HOST . ";port=" . DB_PORT . ";dbname=" . DB_NAME . ";charset=utf8mb4";
            $pdo = new PDO($dsn, DB_USER, DB_PASS, [
                PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::ATTR_EMULATE_PREPARES   => false,
            ]);
        } catch (PDOException $e) {
            http_response_code(500);
            header('Content-Type: application/json');
            die(json_encode([
                'success' => false,
                'message' => 'Koneksi database gagal: ' . $e->getMessage()
            ]));
        }
    }

    return $pdo;
}
