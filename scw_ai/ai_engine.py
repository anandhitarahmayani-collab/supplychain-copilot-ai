"""
STEP 2: AI Summary & Recommendation Engine
=================================================
Ini "otak" utama yang dipakai teman-teman kamu (UI / Backend) buat manggil AI.

Fungsi utama yang di-export:
    generate_ai_report(shipment: dict) -> dict

Alurnya:
    1. Model ML prediksi Risk_Level + probabilitas tiap kelas
    2. Rule engine bandingin nilai fitur shipment vs statistik data historis
       -> nemuin "penyebab" (causes) yang paling berkontribusi
    3. Setiap cause dipetakan ke rekomendasi/solusi yang relevan
    4. Semua digabung jadi 1 laporan siap tampil di UI
"""

import json
import os
import joblib
import pandas as pd

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(_BASE_DIR, 'artifacts', 'risk_model.pkl')
THRESHOLD_PATH = os.path.join(_BASE_DIR, 'artifacts', 'feature_thresholds.json')

_model = joblib.load(MODEL_PATH)
with open(THRESHOLD_PATH) as f:
    _thresholds = json.load(f)

NUMERIC_FEATURES = [
    'Distance_km', 'Weight_MT', 'Fuel_Price_Index',
    'Geopolitical_Risk_Score', 'Carrier_Reliability_Score', 'Lead_Time_Days'
]
CATEGORICAL_FEATURES = ['Transport_Mode', 'Product_Category', 'Weather_Condition']
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

RISKY_WEATHER = {'Hurricane': 'sangat parah', 'Storm': 'parah'}
RISKY_TRANSPORT_NOTE = {
    'Sea': 'jalur laut cenderung lebih rentan keterlambatan akibat cuaca & kepadatan pelabuhan',
    'Rail': 'jalur darat/kereta lintas negara rentan gangguan infrastruktur',
}


# ---------------------------------------------------------------------
# 1. PREDIKSI RISK LEVEL (model ML)
# ---------------------------------------------------------------------
def predict_risk(shipment: dict) -> dict:
    row = pd.DataFrame([{k: shipment[k] for k in FEATURES}])
    pred = _model.predict(row)[0]
    proba = _model.predict_proba(row)[0]
    classes = _model.named_steps['classifier'].classes_
    proba_dict = {cls: round(float(p), 3) for cls, p in zip(classes, proba)}

    # skor 0-100 kontinu, dibobot dari probabilitas tiap kelas
    # (biar UI bisa nampilin gauge/angka, bukan cuma label)
    level_weight = {'LOW': 15, 'MEDIUM': 50, 'HIGH': 85}
    score_estimate = sum(proba_dict.get(cls, 0) * level_weight[cls] for cls in level_weight)

    return {
        'risk_level': pred,
        'risk_probability': proba_dict,
        'risk_score_estimate': round(score_estimate, 1)
    }


# ---------------------------------------------------------------------
# 2. IDENTIFIKASI PENYEBAB (rule-based, dibandingkan ke statistik historis)
# ---------------------------------------------------------------------
def identify_causes(shipment: dict) -> list:
    causes = []

    lt = shipment['Lead_Time_Days']
    th = _thresholds['Lead_Time_Days']
    if lt >= th['p90']:
        causes.append({
            'factor': 'Lead_Time_Days',
            'severity': 'high',
            'description': f"Lead time {lt:.1f} hari — termasuk 10% tertinggi dari histori pengiriman, "
                            f"jauh di atas rata-rata (median {th['p50']:.0f} hari)."
        })
    elif lt >= th['p75']:
        causes.append({
            'factor': 'Lead_Time_Days',
            'severity': 'medium',
            'description': f"Lead time {lt:.1f} hari lebih panjang dari mayoritas pengiriman lain "
                            f"(di atas kuartil-3: {th['p75']:.0f} hari)."
        })

    geo = shipment['Geopolitical_Risk_Score']
    th = _thresholds['Geopolitical_Risk_Score']
    if geo >= th['p90']:
        causes.append({
            'factor': 'Geopolitical_Risk_Score',
            'severity': 'high',
            'description': f"Skor risiko geopolitik di rute ini {geo:.1f}/10 — sangat tinggi, "
                            f"menandakan potensi gangguan kebijakan/keamanan di negara asal atau tujuan."
        })
    elif geo >= th['p75']:
        causes.append({
            'factor': 'Geopolitical_Risk_Score',
            'severity': 'medium',
            'description': f"Skor risiko geopolitik {geo:.1f}/10 di atas rata-rata rute lain."
        })

    weather = shipment['Weather_Condition']
    if weather in RISKY_WEATHER:
        causes.append({
            'factor': 'Weather_Condition',
            'severity': 'high' if weather == 'Hurricane' else 'medium',
            'description': f"Kondisi cuaca saat pengiriman: {weather} ({RISKY_WEATHER[weather]}), "
                            f"berpotensi menyebabkan keterlambatan atau kerusakan barang."
        })

    rel = shipment['Carrier_Reliability_Score']
    th = _thresholds['Carrier_Reliability_Score']
    if rel <= th['p25']:
        causes.append({
            'factor': 'Carrier_Reliability_Score',
            'severity': 'medium',
            'description': f"Skor reliabilitas carrier {rel:.2f} — di bawah 25% carrier dengan performa terendah."
        })

    dist = shipment['Distance_km']
    th = _thresholds['Distance_km']
    if dist >= th['p90']:
        causes.append({
            'factor': 'Distance_km',
            'severity': 'low',
            'description': f"Jarak tempuh {dist:,.0f} km termasuk salah satu rute terjauh, "
                            f"menambah eksposur waktu terhadap gangguan di sepanjang perjalanan."
        })

    transport = shipment['Transport_Mode']
    if transport in RISKY_TRANSPORT_NOTE and (causes):
        # hanya ditambahkan sebagai konteks pendukung, bukan penyebab utama berdiri sendiri
        causes.append({
            'factor': 'Transport_Mode',
            'severity': 'low',
            'description': f"Moda transportasi {transport}: {RISKY_TRANSPORT_NOTE[transport]}."
        })

    # urutkan: high -> medium -> low
    severity_rank = {'high': 0, 'medium': 1, 'low': 2}
    causes.sort(key=lambda c: severity_rank[c['severity']])
    return causes


# ---------------------------------------------------------------------
# 3. REKOMENDASI berdasarkan penyebab + risk level
# ---------------------------------------------------------------------
RECOMMENDATION_MAP = {
    'Lead_Time_Days': "Pertimbangkan rute/moda alternatif dengan lead time lebih pendek, atau tambah buffer stock di gudang tujuan untuk mengantisipasi keterlambatan.",
    'Geopolitical_Risk_Score': "Pantau perkembangan situasi politik/keamanan di wilayah asal-tujuan, siapkan rute alternatif atau supplier cadangan di luar wilayah berisiko.",
    'Weather_Condition': "Cek prakiraan cuaca H-3 sebelum keberangkatan, pertimbangkan penundaan singkat atau alihkan ke moda transportasi yang lebih tahan cuaca ekstrem.",
    'Carrier_Reliability_Score': "Evaluasi ulang carrier yang digunakan, pertimbangkan carrier dengan rekam jejak lebih baik atau tambahkan asuransi pengiriman.",
    'Distance_km': "Pecah pengiriman menjadi beberapa checkpoint/leg untuk mempermudah monitoring di tengah perjalanan.",
    'Transport_Mode': "Untuk barang bernilai tinggi atau sensitif waktu, pertimbangkan moda dengan variabilitas risiko lebih rendah.",
}

OVERALL_ADVICE = {
    'HIGH': "Risiko tinggi — disarankan ada tindakan mitigasi SEBELUM keberangkatan, bukan sekadar dipantau.",
    'MEDIUM': "Risiko sedang — cukup dipantau berkala dan siapkan rencana cadangan (contingency plan).",
    'LOW': "Risiko rendah — proses pengiriman bisa berjalan normal sesuai prosedur standar.",
}


def generate_recommendations(risk_level: str, causes: list) -> list:
    recs = []
    seen = set()
    for c in causes:
        factor = c['factor']
        if factor in RECOMMENDATION_MAP and factor not in seen:
            recs.append(RECOMMENDATION_MAP[factor])
            seen.add(factor)
    if not recs:
        recs.append("Tidak ada faktor risiko dominan yang terdeteksi, lanjutkan proses pengiriman standar.")
    return recs


# ---------------------------------------------------------------------
# 4. GABUNGKAN SEMUA -> LAPORAN AI SUMMARY (fungsi utama, INPUT -> OUTPUT)
# ---------------------------------------------------------------------
def generate_ai_report(shipment: dict) -> dict:
    prediction = predict_risk(shipment)
    causes = identify_causes(shipment)
    recommendations = generate_recommendations(prediction['risk_level'], causes)

    if causes:
        cause_text = " ".join(c['description'] for c in causes[:2])
    else:
        cause_text = "Tidak ditemukan faktor risiko yang menonjol dibanding pengiriman lain."

    summary_text = (
        f"Pengiriman {shipment.get('Shipment_ID', '-')} dari {shipment.get('Origin_Port','-')} "
        f"ke {shipment.get('Destination_Port','-')} diprediksi berisiko {prediction['risk_level']} "
        f"(skor estimasi {prediction['risk_score_estimate']}/100). "
        f"{cause_text} {OVERALL_ADVICE[prediction['risk_level']]}"
    )

    return {
        'shipment_id': shipment.get('Shipment_ID', None),
        'risk_level': prediction['risk_level'],
        'risk_score_estimate': prediction['risk_score_estimate'],
        'risk_probability': prediction['risk_probability'],
        'causes': causes,
        'recommendations': recommendations,
        'summary_text': summary_text,
    }


# ---------------------------------------------------------------------
# DEMO — contoh pemakaian buat dites / ditunjukin ke tim UI & backend
# ---------------------------------------------------------------------
if __name__ == '__main__':
    df = pd.read_csv(os.path.join(_BASE_DIR, 'data', 'supply_chain_risk_final.csv'))

    print("contoh shipment risiko HIGH:")
    sample_high = df[df['Risk_Level'] == 'HIGH'].iloc[0].to_dict()
    report = generate_ai_report(sample_high)
    print(json.dumps(report, indent=2, ensure_ascii=False))

    print("\n" + "=" * 70 + "\n")
    print("contoh shipment risiko LOW:")
    sample_low = df[df['Risk_Level'] == 'LOW'].iloc[0].to_dict()
    report_low = generate_ai_report(sample_low)
    print(json.dumps(report_low, indent=2, ensure_ascii=False))
