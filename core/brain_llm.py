import os
import glob
import re
import random
from openai import OpenAI

KAMUS_GERAKAN = {
    "Greeting": "menyapa dengan ramah",
    "Wave": "melambaikan tangan sapa/pamit",
    "Goodbye": "berpamitan/dadah",
    "Blush": "malu-malu saat dipuji",
    "Clapping": "tepuk tangan memuji/bangga",
    "Peace": "pose dua jari ceria",
    "Jump": "loncat kegirangan/senang",
    "Dance1": "joget/menari asik",
    "Dance2": "menari lincah",
    "Dance3": "menari imut",
    "Dance4": "menari bersemangat",
    "Dance5": "menari gaya bebas",
    "Thinking": "berpikir/menganalisis/menghitung",
    "LookAround": "celingukan penasaran/mencari",
    "Angry": "marah/ngambek imut",
    "Sad": "sedih/kecewa/memelas",
    "Surprised": "kaget/terkejut",
    "Sleepy": "mengantuk/lelah",
    "Relax": "santai/lega",
    "Pose": "bergaya keren/model",
    "FullBody": "memamerkan seluruh tubuh/pakaian",
    "KneeBob": "mengangguk-angguk mengikuti irama",
    "ShakeOut": "peregangan/menggoyangkan badan",
    "Shoot": "gaya menembak/keren",
    "Spin": "berputar senang",
    "Squat": "jongkok/olahraga"
}

class BrainLLM:
    def __init__(self, rag, avatar=None, cam=None, base_url="http://localhost:9931/v1"):
        self.rag = rag
        self.avatar = avatar
        self.cam = cam
        self.client = OpenAI(base_url=base_url, api_key="local")
        self.model_id = "unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL"
        self.history = []

    def _daftar_vrma_dengan_arti(self):
        files = glob.glob("avatar_ui/animations/*.vrma")
        tersedia = []
        for f in files:
            nama = os.path.splitext(os.path.basename(f))[0]
            if "standingidle" in nama.lower():
                continue
            arti = KAMUS_GERAKAN.get(nama, "ekspresi umum")
            tersedia.append((nama, arti))
        random.shuffle(tersedia)  # Acak urutan agar AI tidak bias memilih item pertama terus
        return tersedia

    def pikir_dan_bicara(self, pesan: str, mouth, pakai_kamera: bool = False):
        konteks = self.rag.cari(pesan)
        anim_pairs = self._daftar_vrma_dengan_arti()
        anim_names = [p[0] for p in anim_pairs]
        panduan_str = ", ".join([f"[{n}] ({a})" for n, a in anim_pairs])
        tags_regex = r'(?:\[)?(?:' + '|'.join(re.escape(n) for n in anim_names) + r')(?:\])?'

        system_prompt = (
            "Kamu adalah Miong (Model Intelligent Ong), asisten AI 3D milik Master Ong. "
            "Aturan wajib:\n"
            f"1. Pilih TEPAT SATU tag gerakan yang paling cocok dengan emosi/permintaan user dari kamus ini: {panduan_str}.\n"
            "2. Tulis tag tersebut di PALING AWAL jawabanmu (contoh: [Jump] Hore aku senang sekali!).\n"
            "3. Setelah tag, jawab maksimal 2 kalimat pendek dalam bahasa Indonesia mengalir dengan tanda baca jelas.\n"
            "4. Jangan pernah menyebut nama tag di ucapanmu, tulis angka dengan huruf, dan dilarang memakai emoji.\n\n"
            f"{konteks}"
        )

        kata_visual = ["lihat", "tengok", "kamera", "wajahku", "aku lagi", "ini apa", "di depan", "penampilanku"]
        if pakai_kamera or any(k in pesan.lower() for k in kata_visual):
            img_b64 = self.cam.jepret_base64() if self.cam else ""
            if img_b64:
                print("👁️  [Miong menjepret kamera Logitech C920...]")
                user_content = [
                    {"type": "text", "text": pesan},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                ]
            else:
                user_content = pesan
        else:
            user_content = pesan

        messages = [{"role": "system", "content": system_prompt}] + self.history[-4:]
        messages.append({"role": "user", "content": user_content})

        stream = self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            stream=True,
            max_tokens=120,
            stream_options={"include_usage": True}
        )

        print("Miong : ", end="", flush=True)
        jawaban_penuh = ""
        buffer_kalimat = ""
        info_token = ""
        aksi_terkirim = False

        for chunk in stream:
            if chunk.usage:
                u = chunk.usage
                info_token = f"[Token: {u.total_tokens}/2048 ({(u.total_tokens/2048)*100:.1f}%)]"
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
                        buffer_kalimat = re.sub(tags_regex + r'\s*', '', buffer_kalimat, flags=re.IGNORECASE)
                        aksi_terkirim = True
                        if buffer_kalimat:
                            print(buffer_kalimat, end="", flush=True)
                    elif '[' not in buffer_kalimat and len(buffer_kalimat) > 20:
                        mouth.set_aksi_berikutnya(random.choice(["Greeting", "KneeBob", "Relax", "Pose"]))
                        aksi_terkirim = True
                        print(buffer_kalimat, end="", flush=True)
                else:
                    bersih_kata = re.sub(tags_regex, '', kata, flags=re.IGNORECASE)
                    print(bersih_kata, end="", flush=True)
                    if len(buffer_kalimat.strip()) >= 15 and re.search(r'(?:[.!?,]\s*|\n+)$', buffer_kalimat):
                        teks_kirim = re.sub(tags_regex + r'\s*', '', buffer_kalimat, flags=re.IGNORECASE)
                        mouth.tambah_kalimat(teks_kirim)
                        buffer_kalimat = ""

        if buffer_kalimat.strip():
            teks_sisa = re.sub(tags_regex + r'\s*', '', buffer_kalimat, flags=re.IGNORECASE)
            mouth.tambah_kalimat(teks_sisa)

        print(f" {info_token}")
        jawaban_bersih = re.sub(tags_regex + r'\s*', '', jawaban_penuh, flags=re.IGNORECASE).strip()
        self.history.extend([
            {"role": "user", "content": pesan},
            {"role": "assistant", "content": jawaban_bersih}
        ])
        mouth.tunggu_selesai()
