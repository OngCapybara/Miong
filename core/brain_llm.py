import random
import re
from openai import OpenAI
from core.animasi import (
    bersihkan_tag,
    buat_panduan_dan_regex,
    daftar_vrma_dengan_arti,
)
from core.avatar_vrm import app_state
from core.skill_rag import SkillRAG
from core.web_tool import proses_otomatis as web_proses

KATA_VISUAL = [
    "lihat", "tengok", "kamera", "wajahku",
    "aku lagi", "ini apa", "di depan", "penampilanku",
]


class BrainLLM:
    def __init__(self, rag, avatar=None, cam=None, base_url="http://localhost:9931/v1"):
        self.rag = rag
        self.avatar = avatar
        self.cam = cam
        self.client = OpenAI(base_url=base_url, api_key="local")
        self.model_id = "unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL"
        self.history = []
        self.skill_rag = SkillRAG("workspaces")

    def _susun_prompt(self, mode_aktif: str, pesan: str, panduan_str: str) -> str:
        konteks = self.rag.cari(pesan)
        base_prompt = (
            "Kamu adalah Miong (Model Intelligent Ong), asisten AI 3D milik Master Ong. "
            "Aturan wajib:\n"
            f"1. Pilih TEPAT SATU tag gerakan yang paling cocok dengan emosi/permintaan user dari kamus ini: {panduan_str}.\n"
            "2. Tulis tag tersebut di PALING AWAL jawabanmu (contoh: [Jump] Hore aku senang sekali!).\n"
            "3. Setelah tag, jawab maksimal 2 kalimat pendek dalam bahasa Indonesia mengalir dengan tanda baca jelas.\n"
            "4. Jangan pernah menyebut nama tag di ucapanmu, tulis angka dengan huruf, dan dilarang memakai emoji.\n\n"
            f"{konteks}"
        )

        skill_ctx = self.skill_rag.cari(mode_aktif, pesan) if mode_aktif != "normal" else ""
        if skill_ctx:
            print(f"📚 [SkillRAG] Konteks relevan ditemukan di mode '{mode_aktif}'")

        web_ctx = web_proses(pesan, mode_aktif)
        bagian = [app_state.get("system_context", ""), skill_ctx, web_ctx, base_prompt]
        return "\n\n".join(b for b in bagian if b)

    def _siapkan_user_content(self, pesan: str, pakai_kamera: bool):
        if pakai_kamera or any(k in pesan.lower() for k in KATA_VISUAL):
            img_b64 = self.cam.jepret_base64() if self.cam else ""
            if img_b64:
                print("👁️  [Miong menjepret kamera Logitech C920...]")
                return [
                    {"type": "text", "text": pesan},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                ]
        return pesan

    def pikir_dan_bicara(self, pesan: str, mouth, pakai_kamera: bool = False):
        mode_aktif = app_state.get("mode", "normal")
        anim_names, panduan_str, tags_regex = buat_panduan_dan_regex(daftar_vrma_dengan_arti())
        system_prompt = self._susun_prompt(mode_aktif, pesan, panduan_str)
        user_content = self._siapkan_user_content(pesan, pakai_kamera)

        messages = [{"role": "system", "content": system_prompt}]
        if mode_aktif == "normal":
            messages += self.history[-4:]
        messages.append({"role": "user", "content": user_content})

        stream = self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            stream=True,
            max_tokens=120,
            stream_options={"include_usage": True},
        )

        mode_label = f"[{mode_aktif.upper()}] " if mode_aktif != "normal" else ""
        print(f"Miong {mode_label}: ", end="", flush=True)
        jawaban_penuh, buffer_kalimat, info_token = "", "", ""
        aksi_terkirim = False

        for chunk in stream:
            if chunk.usage:
                u = chunk.usage
                info_token = f"[Token: {u.total_tokens}/4096 ({(u.total_tokens/4096)*100:.1f}%)]"
            if chunk.choices and chunk.choices[0].delta.content:
                kata = chunk.choices[0].delta.content
                jawaban_penuh += kata
                buffer_kalimat += kata

                if not aksi_terkirim:
                    match = re.search(tags_regex, buffer_kalimat, re.IGNORECASE)
                    if match:
                        raw_tag = match.group(0).strip("[]")
                        aksi = next((n for n in anim_names if n.lower() == raw_tag.lower()), "Greeting")
                        mouth.set_aksi_berikutnya(aksi)
                        print(f"[{aksi}] ", end="", flush=True)
                        buffer_kalimat = bersihkan_tag(buffer_kalimat, tags_regex)
                        aksi_terkirim = True
                        if buffer_kalimat:
                            print(buffer_kalimat, end="", flush=True)
                    elif "[" not in buffer_kalimat and len(buffer_kalimat) > 20:
                        mouth.set_aksi_berikutnya(random.choice(["Greeting", "KneeBob", "Relax", "Pose"]))
                        aksi_terkirim = True
                        print(buffer_kalimat, end="", flush=True)
                else:
                    print(re.sub(tags_regex, "", kata, flags=re.IGNORECASE), end="", flush=True)
                    if len(buffer_kalimat.strip()) >= 15 and re.search(r"(?:[.!?,]\s*|\n+)$", buffer_kalimat):
                        mouth.tambah_kalimat(bersihkan_tag(buffer_kalimat, tags_regex))
                        buffer_kalimat = ""

        if buffer_kalimat.strip():
            mouth.tambah_kalimat(bersihkan_tag(buffer_kalimat, tags_regex))

        print(f" {info_token}")
        jawaban_bersih = bersihkan_tag(jawaban_penuh, tags_regex).strip()
        self.history.extend([
            {"role": "user", "content": pesan},
            {"role": "assistant", "content": jawaban_bersih},
        ])
        mouth.tunggu_selesai()