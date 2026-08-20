"""
STEP 1: Training model klasifikasi Risk_Level
=================================================
Tujuan: belajar pola dari data historis (yg sudah punya label Risk_Level)
supaya bisa prediksi risk level shipment BARU yang belum terjadi.

PENTING: 'Disruption_Occurred' TIDAK dipakai sebagai fitur input, karena itu
adalah HASIL (apakah disrupsi beneran kejadian), bukan sesuatu yang kita tau
sebelum shipment jalan. Kalau dipakai, ini namanya data leakage.
"""

import pandas as pd
import numpy as np
import json
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

import os

RANDOM_STATE = 42
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------- 1. Load data ----------
df = pd.read_csv(os.path.join(_BASE_DIR, 'data', 'supply_chain_risk_final.csv'))

# Fitur yang DIKETAHUI sebelum shipment berangkat (aman dipakai)
NUMERIC_FEATURES = [
    'Distance_km', 'Weight_MT', 'Fuel_Price_Index',
    'Geopolitical_Risk_Score', 'Carrier_Reliability_Score', 'Lead_Time_Days'
]
CATEGORICAL_FEATURES = ['Transport_Mode', 'Product_Category', 'Weather_Condition']

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = 'Risk_Level'

X = df[FEATURES]
y = df[TARGET]

# ---------- 2. Split data ----------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
)

# ---------- 3. Preprocessing + Model pipeline ----------
preprocessor = ColumnTransformer(transformers=[
    ('num', 'passthrough', NUMERIC_FEATURES),
    ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_FEATURES)
])

model = RandomForestClassifier(
    n_estimators=300,
    max_depth=8,
    random_state=RANDOM_STATE,
    class_weight='balanced'
)

pipeline = Pipeline(steps=[
    ('preprocess', preprocessor),
    ('classifier', model)
])

# ---------- 4. Train ----------
pipeline.fit(X_train, y_train)

# ---------- 5. Evaluate ----------
y_pred = pipeline.predict(X_test)
print("=== Accuracy ===")
print(round(accuracy_score(y_test, y_pred), 3))
print("\n=== Classification Report ===")
print(classification_report(y_test, y_pred))
print("=== Confusion Matrix (rows=actual, cols=pred) ===")
labels = sorted(y.unique())
print("Labels order:", labels)
print(confusion_matrix(y_test, y_pred, labels=labels))

# ---------- 6. Feature importance (global, buat sanity check) ----------
ohe = pipeline.named_steps['preprocess'].named_transformers_['cat']
cat_names = ohe.get_feature_names_out(CATEGORICAL_FEATURES)
all_feature_names = NUMERIC_FEATURES + list(cat_names)
importances = pipeline.named_steps['classifier'].feature_importances_
fi = sorted(zip(all_feature_names, importances), key=lambda x: -x[1])
print("\n=== Top Feature Importances ===")
for name, val in fi[:12]:
    print(f"{name:35s} {val:.4f}")

# ---------- 7. Simpan model + statistik threshold (buat explanation engine) ----------
os.makedirs(os.path.join(_BASE_DIR, 'artifacts'), exist_ok=True)
joblib.dump(pipeline, os.path.join(_BASE_DIR, 'artifacts', 'risk_model.pkl'))

# Hitung threshold percentile dari NUMERIC_FEATURES di data training,
# dipakai nanti buat nentuin "ini nilai termasuk tinggi/rendah dibanding normal"
thresholds = {}
for col in NUMERIC_FEATURES:
    thresholds[col] = {
        'p25': float(df[col].quantile(0.25)),
        'p50': float(df[col].quantile(0.50)),
        'p75': float(df[col].quantile(0.75)),
        'p90': float(df[col].quantile(0.90)),
    }

with open(os.path.join(_BASE_DIR, 'artifacts', 'feature_thresholds.json'), 'w') as f:
    json.dump(thresholds, f, indent=2)

print("\nModel & thresholds saved to artifacts/")
