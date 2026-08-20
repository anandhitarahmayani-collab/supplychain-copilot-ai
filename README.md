# SupplyChain Copilot AI — Cara Menjalankan (Docker Compose)

Project ini terdiri dari 3 service yang jalan bareng dalam 1 perintah:

| Service | Isi | Port di laptop kamu |
|---|---|---|
| `web` | Aplikasi PHP (dashboard, login, AI Copilot UI) | http://localhost:8080 |
| `ai-api` | AI Copilot (model ML + rule engine + Gemini tool calling) | http://localhost:8000 |
| `db` | MySQL, otomatis ke-import data shipment saat pertama kali jalan | (internal, ga perlu diakses manual) |

## Syarat
- **Docker Desktop** sudah terinstall dan menyala (unduh di docker.com kalau belum punya)
- API key Gemini gratis dari **aistudio.google.com**

## Langkah menjalankan

1. Copy file `.env.example` jadi `.env`:
   ```
   cp .env.example .env
   ```
   (di Windows tanpa `cp`, tinggal duplicate file itu manual lewat File Explorer terus rename jadi `.env`)

2. Buka file `.env`, isi API key Gemini kamu:
   ```
   GEMINI_API_KEY=isi_key_asli_kamu_disini
   ```

3. Di folder ini (yang ada file `docker-compose.yml`), jalankan:
   ```
   docker compose up --build
   ```
   Tunggu sampai muncul tulisan dari ketiga service (`web`, `ai-api`, `db`) tanpa error merah. Database otomatis ke-import di percobaan pertama, jadi proses ini bisa makan waktu 1-2 menit di awal.

4. Buka browser:
   ```
   http://localhost:8080/supplychain/pages/login.php
   ```
   Login pakai:
   - Email: `manajer@supplychain.local`
   - Password: `manajer123`

5. (Opsional) Cek AI service langsung: `http://localhost:8000/docs`

## Menghentikan

```
docker compose down
```

Data database tetap tersimpan (lewat Docker volume) walau container dihentikan. Kalau mau reset total dari nol (data ikut kehapus):
```
docker compose down -v
```

## Kenapa ini penting buat reprodusibilitas
Semua environment (versi PHP, ekstensi database, versi Python, library) sudah "dibungkus" di dalam container, jadi **siapapun yang menjalankan `docker compose up --build` di komputer manapun akan dapat hasil yang identik** — tidak bergantung pada versi XAMPP/Python yang sudah terinstall di laptop masing-masing, port MySQL yang berbeda-beda, atau langkah instalasi manual yang mudah terlewat.

## Troubleshooting singkat
- **Port 8080/8000/3306 sudah dipakai aplikasi lain** → matikan aplikasi lain itu, atau ubah angka port di sisi kiri pada `docker-compose.yml` (misal `"8081:80"`), lalu jalankan ulang.
- **Error saat build ai-api soal library** → pastikan file `scw_ai/artifacts/risk_model.pkl` ada (model hasil training), karena `ai-api` butuh file itu untuk berjalan.
- **AI Copilot bilang "sedang tidak aktif"** → cek log service `ai-api` dengan `docker compose logs ai-api`, biasanya karena `GEMINI_API_KEY` di `.env` belum diisi atau salah.
