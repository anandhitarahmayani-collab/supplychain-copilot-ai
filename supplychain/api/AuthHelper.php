<?php
/**
 * AuthHelper.php
 * ============================================================
 * Autentikasi SEDERHANA berbasis PHP session bawaan (bukan token
 * custom + tabel terpisah lagi). Sesuai arahan panitia: database
 * cukup simpel (users: id, email, username/nama, password).
 *
 * Cara kerja: begitu login sukses, data user disimpan di $_SESSION.
 * Browser otomatis kirim session cookie di setiap request berikutnya,
 * jadi FE tidak perlu simpan/kirim token manual sama sekali.
 * ============================================================
 */

class Auth
{
    private PDO $pdo;

    public function __construct(PDO $pdo)
    {
        $this->pdo = $pdo;
        if (session_status() === PHP_SESSION_NONE) {
            session_start();
        }
    }

    public function login(string $email, string $password): ?array
    {
        $stmt = $this->pdo->prepare("SELECT * FROM users WHERE email = :email LIMIT 1");
        $stmt->execute(['email' => $email]);
        $user = $stmt->fetch();

        if (!$user || !password_verify($password, $user['password_hash'])) {
            return null;
        }

        unset($user['password_hash']);
        $_SESSION['user'] = $user;

        return ['user' => $user];
    }

    public function logout(): void
    {
        $_SESSION = [];
        if (ini_get('session.use_cookies')) {
            $params = session_get_cookie_params();
            setcookie(session_name(), '', time() - 42000, $params['path'], $params['domain'], $params['secure'], $params['httponly']);
        }
        session_destroy();
    }

    /**
     * Panggil di endpoint yang butuh login. Akan langsung
     * hentikan request (401) kalau belum ada sesi login.
     */
    public function requireAuth(): array
    {
        if (empty($_SESSION['user'])) {
            Response::error('Unauthorized: silakan login kembali.', 401);
        }
        return $_SESSION['user'];
    }

    public function currentUser(): ?array
    {
        return $_SESSION['user'] ?? null;
    }
}
