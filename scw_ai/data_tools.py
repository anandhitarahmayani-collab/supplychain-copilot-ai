"""
data_tools.py
=================================================
Fungsi-fungsi "tools" yang bisa dipanggil LLM buat jawab pertanyaan
seputar dataset shipment. LLM TIDAK boleh ngitung/nebak sendiri,
dia HARUS manggil fungsi di sini biar jawabannya akurat & bisa dipertanggung-jawabkan.

2 fungsi utama:
    get_shipment_detail(shipment_id)  -> detail + AI report 1 shipment
    query_shipments(filters, group_by) -> hitung/filter banyak shipment sekaligus
"""

import os
import pandas as pd
from ai_engine import generate_ai_report

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DF = pd.read_csv(os.path.join(_BASE_DIR, 'data', 'supply_chain_risk_final.csv'))

# kolom yang BOLEH dipakai buat filter/group -> dibatasin biar LLM ga bisa
# nyoba akses/filter kolom aneh-aneh atau nyuntik kode
ALLOWED_FILTER_COLUMNS = {
    'Origin_Port', 'Destination_Port', 'Transport_Mode',
    'Product_Category', 'Weather_Condition', 'Risk_Level'
}
ALLOWED_GROUPBY_COLUMNS = ALLOWED_FILTER_COLUMNS


def get_shipment_detail(shipment_id: str) -> dict:
    """Cari 1 shipment spesifik by ID, kembalikan AI report lengkapnya."""
    row = _DF[_DF['Shipment_ID'].str.upper() == shipment_id.strip().upper()]
    if row.empty:
        return {'error': f"Shipment_ID '{shipment_id}' tidak ditemukan di dataset."}
    return generate_ai_report(row.iloc[0].to_dict())


def query_shipments(filters: dict = None, group_by: str = None) -> dict:
    """
    Filter & agregasi dataset.
    filters: dict contoh {"Origin_Port": "Singapore", "Risk_Level": "HIGH"}
    group_by: nama 1 kolom buat dikelompokkin, contoh "Risk_Level"

    Selalu return count total + breakdown (kalau group_by diisi).
    """
    filters = filters or {}
    df = _DF.copy()
    applied = {}

    for col, val in filters.items():
        if col not in ALLOWED_FILTER_COLUMNS:
            return {'error': f"Kolom '{col}' tidak bisa difilter. "
                              f"Kolom yang valid: {sorted(ALLOWED_FILTER_COLUMNS)}"}
        # pencarian case-insensitive, exact match
        mask = df[col].astype(str).str.lower() == str(val).lower()
        df = df[mask]
        applied[col] = val

    result = {
        'filters_applied': applied,
        'total_shipments': int(len(df)),
    }

    if group_by:
        if group_by not in ALLOWED_GROUPBY_COLUMNS:
            return {'error': f"Kolom '{group_by}' tidak bisa dipakai group_by. "
                              f"Kolom yang valid: {sorted(ALLOWED_GROUPBY_COLUMNS)}"}
        breakdown = df[group_by].value_counts().to_dict()
        result['breakdown_by_' + group_by] = breakdown

    if len(df) > 0:
        result['avg_risk_score'] = round(float(df['Risk_Score'].mean()), 1)
        result['risk_level_distribution'] = df['Risk_Level'].value_counts().to_dict()

    return result


# ---------------------------------------------------------------------
# Skema tool buat dikasih ke LLM (format Anthropic tool-use)
# ---------------------------------------------------------------------
TOOLS_SCHEMA = [
    {
        "name": "get_shipment_detail",
        "description": (
            "Ambil detail dan laporan AI (risk level, penyebab, rekomendasi) "
            "untuk SATU shipment berdasarkan Shipment_ID. Gunakan ini kalau user "
            "nanya tentang shipment tertentu, misal 'kenapa SC-10000 berisiko tinggi?'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "shipment_id": {"type": "string", "description": "Contoh: SC-10000"}
            },
            "required": ["shipment_id"]
        }
    },
    {
        "name": "query_shipments",
        "description": (
            "Filter dan/atau agregasi banyak shipment sekaligus dari dataset. "
            "Gunakan ini untuk pertanyaan agregat, misal 'ada berapa shipment HIGH dari Singapore?' "
            "atau 'breakdown risk level untuk pengiriman lewat laut'. "
            f"Kolom yang valid untuk filter/group_by: {sorted(ALLOWED_FILTER_COLUMNS)}."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "filters": {
                    "type": "object",
                    "description": "Dict kolom:nilai buat filter, contoh {\"Origin_Port\": \"Singapore\", \"Risk_Level\": \"HIGH\"}"
                },
                "group_by": {
                    "type": "string",
                    "description": "Nama 1 kolom buat breakdown, contoh 'Risk_Level'"
                }
            },
            "required": []
        }
    }
]


if __name__ == '__main__':
    import json
    print("=== Test get_shipment_detail ===")
    print(json.dumps(get_shipment_detail("SC-10000"), indent=2, ensure_ascii=False)[:400], "...")

    print("\n=== Test query_shipments: HIGH risk dari Singapore ===")
    print(json.dumps(
        query_shipments(filters={"Origin_Port": "Singapore", "Risk_Level": "HIGH"}),
        indent=2, ensure_ascii=False
    ))

    print("\n=== Test query_shipments: breakdown per Risk_Level utk moda Sea ===")
    print(json.dumps(
        query_shipments(filters={"Transport_Mode": "Sea"}, group_by="Risk_Level"),
        indent=2, ensure_ascii=False
    ))

    print("\n=== Test kolom invalid (harus error terkontrol) ===")
    print(json.dumps(query_shipments(filters={"Weight_MT": 100}), indent=2, ensure_ascii=False))
