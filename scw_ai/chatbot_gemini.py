"""
chatbot_gemini.py
=================================================
Versi Gemini API dari SupplyChain Copilot (gratis, gantiin chatbot.py yang pakai Claude).

Cara kerjanya sama kayak versi Claude:
  - LLM cuma "penerjemah" pertanyaan -> manggil fungsi Python di data_tools.py -> susun jawaban
  - LLM TIDAK boleh ngarang jawaban sendiri di luar hasil tools

Bedanya: SDK Gemini (`google-genai`) punya fitur "automatic function calling" —
kita tinggal kasih fungsi Python asli (get_shipment_detail, query_shipments) sebagai
tools, dan SDK-nya otomatis yang manggil fungsi itu kalau dibutuhin. Jadi kodenya
lebih pendek dibanding versi Claude (ga perlu bikin loop tool-use manual).

SETUP:
  1. pip install google-genai
  2. Bikin API key gratis di https://aistudio.google.com (menu "Get API Key")
  3. Set sebagai environment variable:
       Windows PowerShell: $env:GEMINI_API_KEY="AIzaSy...xxxxx"
       Windows CMD:        set GEMINI_API_KEY=AIzaSy...xxxxx
  4. python chatbot_gemini.py
"""

import os
from google import genai
from google.genai import types

from data_tools import get_shipment_detail, query_shipments

MODEL = "gemini-flash-lite-latest"  # varian "Lite" -> biasanya jatah RPM tier gratis lebih longgar

SYSTEM_PROMPT = """Kamu adalah SupplyChain Copilot, asisten AI yang HANYA menjawab
pertanyaan seputar dataset risiko pengiriman (supply chain shipment risk) yang tersedia
lewat tools get_shipment_detail dan query_shipments.

ATURAN KETAT:
1. Kamu HANYA boleh menjawab berdasarkan hasil pemanggilan tools yang tersedia.
   JANGAN PERNAH mengarang angka, shipment ID, atau kesimpulan yang tidak berasal dari tool result.
2. Kalau pertanyaan user TIDAK berhubungan dengan dataset shipment risk ini
   (misal nanya resep masakan, berita, coding, atau topik umum lainnya),
   tolak dengan sopan dan bilang kamu hanya bisa bantu soal data supply chain risk ini.
3. Kalau shipment yang ditanya tidak ditemukan (tool mengembalikan error),
   sampaikan itu apa adanya ke user, jangan menebak-nebak.
4. Jawab dengan bahasa yang sama dengan bahasa pertanyaan user.
5. Jawaban ringkas, jelas, dan sertakan angka/fakta konkret dari tool result.
"""


_client = None  # disimpan di sini biar ga ke-garbage-collected / ketutup sebelum waktunya


def _get_client() -> genai.Client:
    global _client
    if _client is not None:
        return _client
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY belum di-set. Set dulu environment variable-nya, "
            "contoh (PowerShell): $env:GEMINI_API_KEY=\"AIzaSy...\""
        )
    _client = genai.Client(api_key=api_key)
    return _client


def start_chat():
    """Bikin sesi chat baru. Riwayat percakapan otomatis kesimpen di object ini."""
    client = _get_client()
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        # kasih fungsi Python asli -> SDK otomatis generate skema & manggil fungsinya
        tools=[get_shipment_detail, query_shipments],
    )
    return client.chats.create(model=MODEL, config=config)


def ask(chat, question: str) -> str:
    response = chat.send_message(question)
    return response.text


if __name__ == "__main__":
    print("SupplyChain Copilot (Gemini) — ketik 'exit' buat keluar\n")
    chat_session = start_chat()
    while True:
        q = input("Kamu: ")
        if q.strip().lower() in ("exit", "quit"):
            break
        try:
            answer = ask(chat_session, q)
        except Exception as e:
            answer = f"[Terjadi error: {e}]"
        print("Copilot:", answer, "\n")
