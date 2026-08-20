"""
api.py
=================================================
Bungkus semua fungsi AI (model + rule engine + chatbot) jadi REST API,
biar teman FE/BE bisa manggil lewat HTTP request biasa — ga peduli mereka
pakai bahasa/framework apa (Node.js, PHP, React, dll), yang penting bisa
kirim HTTP request.

ENDPOINTS:
  GET  /health
       -> cek API nyala apa ga

  GET  /shipment/{shipment_id}
       -> AI report lengkap 1 shipment (model + penyebab + rekomendasi)

  POST /query
       body: {"filters": {"Origin_Port": "Singapore", "Risk_Level": "HIGH"}, "group_by": "Risk_Level"}
       -> hasil filter/agregat dataset

  POST /chat
       body: {"session_id": "abc123", "message": "Kenapa SC-10000 berisiko tinggi?"}
       -> jawaban chatbot (pakai Gemini), otomatis inget riwayat percakapan per session_id

SETUP:
  pip install fastapi uvicorn google-genai
  set GEMINI_API_KEY=xxxxx        (Windows CMD)
  python api.py
  -> API jalan di http://localhost:8000
  -> Dokumentasi otomatis (buat dicoba langsung dari browser): http://localhost:8000/docs
"""

from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from data_tools import get_shipment_detail, query_shipments
import chatbot_gemini as bot

app = FastAPI(title="SupplyChain Copilot AI API")

# CORS dibuka lebar biar gampang dites dari FE (React/dll) waktu development.
# NOTE buat tim BE: kalau udah mau dipakai serius / production, ganti allow_origins
# jadi daftar domain FE yang spesifik, jangan biarin "*" terus.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# nyimpen sesi chat per session_id di memory (cukup buat demo/lomba;
# kalau mau lebih serius/production, ganti ke penyimpanan yang persist kayak redis/db)
_chat_sessions = {}


class QueryRequest(BaseModel):
    filters: Optional[dict] = None
    group_by: Optional[str] = None


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/shipment/{shipment_id}")
def shipment_detail(shipment_id: str):
    result = get_shipment_detail(shipment_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.post("/query")
def query(req: QueryRequest):
    result = query_shipments(filters=req.filters, group_by=req.group_by)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/chat")
def chat(req: ChatRequest):
    if req.session_id not in _chat_sessions:
        _chat_sessions[req.session_id] = bot.start_chat()
    session = _chat_sessions[req.session_id]

    try:
        answer = bot.ask(session, req.message)
    except Exception as e:
        # Biasanya ini kejadian kalau server Gemini lagi sibuk/overload (503),
        # atau error sementara lain dari sisi Google. Jangan biarkan error mentah
        # (500 generik) sampai ke user -> kasih pesan yang jelas + tetap 200
        # biar PHP di sisi web bisa nampilin pesannya apa adanya ke user.
        error_type = type(e).__name__
        answer = (
            f"Maaf, AI Copilot sedang mengalami gangguan sementara ({error_type}). "
            "Ini biasanya karena server AI sedang sibuk — coba tanyakan lagi beberapa saat lagi."
        )
        print(f"[chat] Error saat memproses pertanyaan: {e}")  # tetap tercatat di log Docker

    return {"session_id": req.session_id, "answer": answer}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
