import os
import glob
import chromadb
from openai import OpenAI

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEMORY_DIR = os.path.join(BASE_DIR, "memory")

sections = []
for filepath in glob.glob(os.path.join(MEMORY_DIR, "*.md")):
    with open(filepath, "r", encoding="utf-8") as f:
        for part in f.read().split("## "):
            if part.strip():
                sections.append(f"[{os.path.basename(filepath)}]\n{part.strip()}")

chroma = chromadb.Client()
collection = chroma.create_collection("memori_robot")
if sections:
    collection.add(
        documents=sections,
        ids=[f"doc_{i}" for i in range(len(sections))]
    )

MODEL_ID = "unsloth/Qwen3-4B-Instruct-2507-GGUF:UD-Q4_K_XL"
client = OpenAI(base_url="http://localhost:9931/v1", api_key="local")
chat_history = []

def ngobrol(pesan: str):
    if collection.count() > 0:
        hasil = collection.query(query_texts=[pesan], n_results=2)
        konteks = "\n\n".join(hasil["documents"][0])
    else:
        konteks = ""

    system_prompt = (
        "Kamu adalah AI asisten pribadi sekaligus otak robot mobil milik Master. "
        "Gunakan informasi berikut untuk mengenal Master dan menjawab dengan natural:\n\n"
        f"{konteks}"
    )

    messages = [{"role": "system", "content": system_prompt}] + chat_history[-6:]
    messages.append({"role": "user", "content": pesan})

    res = client.chat.completions.create(model=MODEL_ID, messages=messages)
    jawaban = res.choices[0].message.content

    u = res.usage
    persen = (u.total_tokens / 4096) * 100
    info_token = f"[Token: {u.total_tokens}/4096 ({persen:.1f}%) | In: {u.prompt_tokens}, Out: {u.completion_tokens}]"

    chat_history.extend([
        {"role": "user", "content": pesan},
        {"role": "assistant", "content": jawaban}
    ])
    return jawaban, info_token

print("AI siap! Ketik 'keluar' untuk berhenti.")
while True:
    teks = input("\nMaster: ")
    if teks.lower() in ["exit", "keluar"]:
        break
    jawaban, info = ngobrol(teks)
    print(f"AI: {jawaban}\n    {info}")