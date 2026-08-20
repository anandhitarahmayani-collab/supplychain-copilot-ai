# SupplyChain Copilot AI — Web App (PHP)

Sesuai batasan MVP lomba: aplikasi ini **hanya punya 1 alur interaksi inti** —
login, lalu tanya-jawab dengan AI Copilot. Tidak ada dashboard analitik,
halaman riwayat, atau fitur pelengkap lain.

## Struktur folder

```
supplychain/
├── pages/
│   ├── login.php          -> halaman login
│   ├── ai-copilot.php     -> satu-satunya halaman utama (chat AI)
│   └── partials/
│       └── sidebar.php     -> sidebar (logo + profil user + logout)
├── api/
│   ├── auth.php            -> login / logout / cek sesi (session-based)
│   ├── ai_summary.php      -> endpoint inti AI Copilot
│   ├── AuthHelper.php      -> class Auth (PHP session)
│   ├── AiEngine.php        -> rule engine (penyebab & rekomendasi)
│   ├── Response.php        -> helper format response JSON
│   └── feature_thresholds.json
├── js/
│   ├── auth.js              -> login/logout dari sisi browser
│   ├── api.js               -> pemanggil endpoint API
│   └── copilot.js           -> logic chat UI + riwayat 24 jam (localStorage)
├── config/database.php      -> koneksi PDO (baca env var Docker / default lokal)
├── sql/supplychain.sql      -> schema + data (auto-import saat Docker pertama kali jalan)
└── Dockerfile
```

## Alur login

Login sekarang pakai **PHP session bawaan** (cookie), bukan token custom
lagi. Database `users` isinya cuma 3 kolom: `username`, `email`,
`password_hash` — sesuai arahan panitia soal "database yang simpel".

Akun default:
- Email: `manajer@supplychain.local`
- Password: `manajer123`

## Alur AI Copilot

1. User ketik pertanyaan di kolom chat
2. `js/copilot.js` mendeteksi apakah pertanyaan menyebut ID shipment
   spesifik (pola `SC-xxxxx`) atau pertanyaan bebas
3. Request dikirim ke `api/ai_summary.php`:
   - **ID shipment spesifik** -> dihitung langsung oleh `AiEngine.php`
     (rule engine PHP) dari data di tabel `shipments`
   - **Pertanyaan bebas** -> diteruskan (proxy via cURL) ke AI Copilot
     Python (`scw_ai/api.py`) yang pakai model ML + Gemini + tool calling
4. Jawaban ditampilkan di chat, dan disimpan di `localStorage` browser
   (kadaluarsa otomatis setelah 24 jam) supaya riwayat chat tetap ada
   walau pindah-pindah halaman

## Menjalankan

Lihat `README.md` di root project (bukan folder ini) untuk cara
menjalankan seluruh sistem lewat `docker compose up --build`.
