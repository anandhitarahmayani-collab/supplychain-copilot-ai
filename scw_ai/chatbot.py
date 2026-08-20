"""
chatbot.py
=================================================
Chatbot yang HANYA bisa jawab pertanyaan seputar dataset supply chain risk.

Cara kerjanya:
  1. User nanya sesuatu (bahasa natural)
  2. Dikirim ke Claude API bareng daftar "tools" (data_tools.py) + system prompt
     yang ngebatesin dia cuma boleh jawab pake tools itu
  3. Kalau Claude butuh data, dia minta panggil tool (get_shipment_detail /
     query_shipments) -> kita jalanin fungsi Python-nya -> hasilnya dikirim balik
  4. Claude susun jawaban akhir dalam bahasa natural berdasarkan data ASLI dari tools
     (bukan ngarang sendiri)

SETUP:
  1. pip install anthropic
  2. Dapetin API key di https://console.anthropic.com -> set sebagai environment variable:
       Windows (cmd):   set ANTHROPIC_API_KEY=sk-ant-xxxxx
       Windows (PowerShell): $env:ANTHROPIC_API_KEY="sk-ant-xxxxx"
  3. python chatbot.py
"""

import os
import json
import anthropic

from data_tools import get_shipment_detail, query_shipments, TOOLS_SCHEMA

MODEL = "claude-sonnet-4-5"  # bisa diganti ke model lain sesuai kebutuhan/budget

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

_client = anthropic.Anthropic()  # otomatis baca ANTHROPIC_API_KEY dari environment

_TOOL_FUNCTIONS = {
    "get_shipment_detail": lambda inp: get_shipment_detail(inp["shipment_id"]),
    "query_shipments": lambda inp: query_shipments(
        filters=inp.get("filters"), group_by=inp.get("group_by")
    ),
}


def ask(question: str, history: list = None) -> tuple:
    """
    Kirim 1 pertanyaan user, jalanin tool-loop sampai dapat jawaban final.
    Return (jawaban_text, updated_history) -> history dipakai buat multi-turn chat.
    """
    history = history or []
    messages = history + [{"role": "user", "content": question}]

    while True:
        response = _client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS_SCHEMA,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            # sudah final answer, ga ada tool yang dipanggil lagi
            final_text = "".join(
                block.text for block in response.content if block.type == "text"
            )
            return final_text, messages

        # ada tool_use -> jalanin fungsi lokal, kirim hasilnya balik
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                fn = _TOOL_FUNCTIONS.get(block.name)
                if fn is None:
                    result = {"error": f"Tool '{block.name}' tidak dikenal."}
                else:
                    result = fn(block.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result, ensure_ascii=False)
                })
        messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    print("SupplyChain Copilot — ketik 'exit' buat keluar\n")
    chat_history = []
    while True:
        q = input("Kamu: ")
        if q.strip().lower() in ("exit", "quit"):
            break
        answer, chat_history = ask(q, chat_history)
        print("Copilot:", answer, "\n")
