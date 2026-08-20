# SupplyChain Copilot AI — AI Modeling & Recommendation (Orang 2)

## Ringkasan pendekatan
Dipakai 2 lapis, biar ada "model AI" beneran DAN laporan yang bisa dibaca manusia:

1. **Model ML (Random Forest Classifier)** → prediksi `Risk_Level` (LOW/MEDIUM/HIGH) dari data shipment.
   Akurasi di test set: **97.3%**.
2. **Rule-based explanation engine** → membandingkan nilai fitur shipment vs statistik histori
   (percentile), lalu generate **penyebab** dan **rekomendasi** yang relevan.

Kenapa `Disruption_Occurred` TIDAK dipakai sebagai input model: kolom itu adalah HASIL
(apakah disrupsi beneran terjadi), bukan info yang kamu tahu sebelum shipment berangkat.
Kalau dipakai, modelnya "curang" (data leakage) — akurasi kelihatan tinggi tapi ga akan
kepakai di real case. Ini poin bagus buat dijelasin ke juri kalau ditanya.

## Isi folder
```
1_train_model.py       -> training model, evaluasi, simpan model ke artifacts/
2_ai_engine.py          -> fungsi utama generate_ai_report() + demo
artifacts/
  risk_model.pkl        -> model terlatih (siap pakai)
  feature_thresholds.json -> statistik percentile buat rule engine
```

## Step-by-step yang udah dikerjain

1. **Eksplorasi data** — cek distribusi Risk_Level (MEDIUM 1958, LOW 1874, HIGH 1168),
   cek fitur mana yang paling ngaruh ke Risk_Score:
   `Lead_Time_Days` (korelasi 0.64) > `Geopolitical_Risk_Score` (0.46) >
   `Weather_Condition` (Hurricane jauh lebih tinggi dari Clear) > `Carrier_Reliability_Score` (berbanding terbalik).

2. **Pilih fitur yang aman dipakai** (exclude `Disruption_Occurred`, exclude `Weight_MT`/`Fuel_Price_Index` yang hampir ga ngaruh tapi tetap dimasukin karena ada dikit sinyal).

3. **Training model** (`1_train_model.py`):
   - Encode kategorikal (Transport_Mode, Product_Category, Weather_Condition) pakai One-Hot Encoding
   - Split 80/20, train `RandomForestClassifier`
   - Evaluasi pakai accuracy + classification report + confusion matrix
   - Simpan model & threshold statistik

4. **Bangun explanation engine** (`2_ai_engine.py`):
   - `predict_risk()` → panggil model, keluarin risk_level + probabilitas + skor 0-100
   - `identify_causes()` → bandingin nilai shipment vs percentile historis, kasih alasan per faktor
   - `generate_recommendations()` → mapping tiap penyebab ke solusi konkret
   - `generate_ai_report()` → gabungin semua jadi 1 output laporan

## Cara pakai (buat kamu / teman tim)

```python
from ai_engine import generate_ai_report

shipment = {
    "Shipment_ID": "SC-99999",
    "Origin_Port": "Singapore",
    "Destination_Port": "Los Angeles",
    "Transport_Mode": "Sea",
    "Product_Category": "Electronics",
    "Distance_km": 14200,
    "Weight_MT": 300,
    "Fuel_Price_Index": 3.1,
    "Geopolitical_Risk_Score": 7.2,
    "Weather_Condition": "Storm",
    "Carrier_Reliability_Score": 0.6,
    "Lead_Time_Days": 38,
}

report = generate_ai_report(shipment)
print(report["summary_text"])
```

## Format output (buat di-handoff ke Orang UI & Orang Backend)

```json
{
  "shipment_id": "SC-10000",
  "risk_level": "HIGH",
  "risk_score_estimate": 84.4,
  "risk_probability": {"HIGH": 0.985, "MEDIUM": 0.012, "LOW": 0.003},
  "causes": [
    {"factor": "Weather_Condition", "severity": "high", "description": "..."},
    {"factor": "Lead_Time_Days", "severity": "medium", "description": "..."}
  ],
  "recommendations": [
    "Cek prakiraan cuaca H-3 sebelum keberangkatan...",
    "Pertimbangkan rute/moda alternatif dengan lead time lebih pendek..."
  ],
  "summary_text": "Pengiriman SC-10000 dari Singapore ke Los Angeles diprediksi berisiko HIGH ..."
}
```

Field ini yang bisa langsung dipetakan ke UI kamu:
- `risk_level` + warna badge (merah/kuning/hijau)
- `risk_score_estimate` buat gauge/progress bar
- `causes[].description` buat bagian "Penyebab"
- `recommendations` buat bagian "Rekomendasi"
- `summary_text` kalau butuh satu paragraf ringkas siap tampil

## Kalau mau dikembangin lagi (opsional, buat nilai plus)
- Ganti Random Forest jadi XGBoost/LightGBM kalau mau coba model lain, tinggal ganti bagian classifier di `1_train_model.py`.
- Tambah fitur turunan dari `Date` (misal bulan → musim hujan/badai) kalau mau tangkep pola musiman.
- `causes` sekarang dibatasi 2 penyebab utama di `summary_text`, bisa diubah kalau juri mau versi lebih detail.

---

## Layer Chatbot (opsional — kalau AI-nya mau dibikin conversational)

Tambahan file:
```
data_tools.py        -> fungsi query dataset (dipanggil chatbot, BUKAN dijawab LLM sendiri)
chatbot_gemini.py     -> REKOMENDASI: pakai Gemini API (gratis, tier permanen bukan trial)
chatbot.py            -> versi Claude API (butuh saldo berbayar, disimpan sebagai referensi)
```

**Prinsip pentingnya:** LLM di sini TIDAK boleh nebak/ngitung/nyimpulkan sendiri.
Dia cuma "penerjemah" pertanyaan bahasa natural -> manggil fungsi Python yang sudah
pasti benar (model ML + dataset asli) -> susun ulang hasilnya jadi kalimat.
Ini yang bikin dia otomatis terbatas cuma jawab soal dataset:
- Tools yang dikasih ke LLM CUMA 2: `get_shipment_detail` (buat 1 shipment) dan
  `query_shipments` (buat filter/agregat, misal "ada berapa shipment HIGH dari Singapore?")
- System prompt eksplisit nyuruh dia nolak pertanyaan di luar topik ini
- Kolom yang bisa difilter/group dibatasin (`ALLOWED_FILTER_COLUMNS` di `data_tools.py`)
  biar ga ada yang aneh-aneh

### Cara setup (Gemini — dipakai duluan karena gratis)
```
pip install google-genai
```
Bikin API key gratis di **aistudio.google.com** (menu "Get API Key", tinggal login pakai
akun Google biasa, ga perlu kartu kredit). Set sebagai environment variable:
```
# Windows PowerShell
$env:GEMINI_API_KEY="AIzaSy...xxxxx"

# Windows CMD
set GEMINI_API_KEY=AIzaSy...xxxxx
```
Lalu jalanin:
```
python chatbot_gemini.py
```

⚠️ **PENTING soal keamanan API key:** jangan pernah paste API key (punya provider manapun)
ke chat AI, grup, atau tempat manapun yang bisa dilihat orang lain. Kalau kepencet ke-paste
gitu tanpa sengaja, langsung revoke/hapus key itu di dashboard-nya dan bikin yang baru.

### Kalau nanti mau balik ke Claude API (`chatbot.py`)
Konsepnya identik, cuma beda cara SDK-nya manggil model & tool. Perlu isi saldo dulu
di console.anthropic.com (Plans & Billing) karena Claude API ga ada tier gratis permanen.

### Contoh interaksi yang seharusnya bisa dijawab
- "Kenapa SC-10000 risikonya tinggi?" -> panggil `get_shipment_detail`
- "Ada berapa shipment HIGH dari Singapore?" -> panggil `query_shipments`
- "Breakdown risk level untuk pengiriman lewat laut gimana?" -> panggil `query_shipments` dengan group_by
- "Resep nasi goreng gimana?" -> HARUS ditolak (di luar topik dataset)

### Catatan
Bagian pemanggilan API di `chatbot_gemini.py` dan `chatbot.py` belum sempat dites end-to-end
(butuh API key + koneksi internet yang ga tersedia waktu aku bikin ini). Fungsi-fungsi di
`data_tools.py` sudah dites dan jalan normal. Kalau pas dicoba ada error terkait format API
(misal ada perubahan di SDK), cek dokumentasi terbaru di https://ai.google.dev/gemini-api/docs
dan kasih tau aku error-nya, nanti aku bantu benerin.

---

## Integrasi ke tim FE & BE (`api.py`)

Karena tugas kamu cuma bagian AI modeling, cara paling gampang buat "nyerahin" hasilnya ke
tim FE/BE adalah dengan **membungkus semuanya jadi 1 API kecil** — jadi mereka ga perlu install
Python/scikit-learn/dsb, cukup kirim HTTP request biasa dari bahasa/framework apapun yang
mereka pakai (Node.js, PHP, React langsung, dll).

### Cara jalanin API-nya
```
pip install fastapi uvicorn
set GEMINI_API_KEY=xxxxx        (Windows CMD, isi API key Gemini kamu)
python api.py
```
API-nya jalan di `http://localhost:8000`. Buka `http://localhost:8000/docs` di browser buat
liat dokumentasi otomatis dan COBA LANGSUNG endpoint-nya tanpa perlu nulis kode apapun.

### Endpoint yang tersedia
| Endpoint | Method | Kegunaan |
|---|---|---|
| `/health` | GET | Cek API nyala apa ga |
| `/shipment/{shipment_id}` | GET | AI report lengkap 1 shipment (contoh: `/shipment/SC-10000`) |
| `/query` | POST | Filter/agregat dataset. Body: `{"filters": {"Origin_Port": "Singapore"}, "group_by": "Risk_Level"}` |
| `/chat` | POST | Chatbot. Body: `{"session_id": "abc123", "message": "Kenapa SC-10000 HIGH?"}` |

### Yang perlu kamu kasih ke tim FE/BE
1. Seluruh folder `scw_ai/` ini (atau minimal: `api.py`, `ai_engine.py`, `data_tools.py`,
   `chatbot_gemini.py`, folder `artifacts/`, folder `data/`)
2. Info: "jalanin `python api.py`, nanti API aktif di `localhost:8000`, dokumentasinya di
   `localhost:8000/docs`"
3. Kalau FE/BE jalan di komputer yang beda (bukan 1 laptop bareng kamu pas demo), ganti
   `localhost` di URL yang mereka pakai jadi alamat IP komputer kamu di jaringan yang sama.
4. Kalau nanti mau di-deploy (bukan cuma buat demo lokal), API ini bisa di-hosting di
   layanan gratis kayak Render/Railway — tapi itu di luar scope tugas kamu, bisa didiskusiin
   bareng yang megang bagian deployment.

### Kalau tim BE-nya pakai Python juga
Kalau BE juga ditulis di Python (misal juga pakai FastAPI/Flask), mereka bisa juga
langsung `import` fungsi dari `ai_engine.py` / `data_tools.py` tanpa lewat HTTP sama sekali
— tapi cara ini bikin AI & BE jadi 1 aplikasi yang sama, jadi didiskusiin dulu sama mereka
mana yang lebih cocok buat arsitektur kalian.



