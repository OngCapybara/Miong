import os
import json
import subprocess
import sounddevice as sd
from faster_whisper import WhisperModel
from f5_tts.api import F5TTS

# Pastikan path selalu mengarah ke root proyek ~/robot_ai
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICES_DIR = os.path.join(BASE_DIR, "voices")
CONFIG_FILE = os.path.join(VOICES_DIR, "voices.json")
INDO_CKPT = os.path.join(VOICES_DIR, "model_indo", "f5_tts_indo_v2.pt")

def load_voices():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"active": "rem", "profiles": {}}

def save_voices(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

print("=== 🎙️ Miong Voice Calibrator (Logat Indonesia) ===")
file_asal = input("1. Path file audio asal (.wav / .mp3): ").strip()
if not os.path.exists(file_asal):
    # Cek jika user mengetik nama file yang ada di dalam folder voices/
    alt_path = os.path.join(VOICES_DIR, file_asal)
    if os.path.exists(alt_path):
        file_asal = alt_path
    else:
        print(f"❌ File '{file_asal}' tidak ditemukan!")
        exit(1)

nama_profil = input("2. Nama profil suara baru (misal: rem_indo, ceria, kalem): ").strip().lower()
mulai_detik = input("3. Mulai potong dari detik ke berapa? (default 0): ").strip() or "0"
durasi = input("4. Durasi sampel dalam detik? (rekomendasi 5): ").strip() or "5"

os.makedirs(VOICES_DIR, exist_ok=True)
rel_output = f"voices/{nama_profil}.wav"
abs_output = os.path.join(BASE_DIR, rel_output)

# Potong & konversi ke Mono 24kHz bersih memakai ffmpeg
subprocess.run([
    "ffmpeg", "-y", "-ss", mulai_detik, "-t", durasi,
    "-i", file_asal, "-ac", "1", "-ar", "24000", abs_output
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

print("🔍 Mendeteksi transkrip sampel dengan Whisper CPU...")
stt = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = stt.transcribe(abs_output)
teks_terdeteksi = " ".join([s.text for s in segs]).strip()
print(f"   Hasil deteksi: '{teks_terdeteksi}'")

ref_text = input("5. Tekan ENTER jika sudah cocok, atau ketik transkrip manual: ").strip()
if not ref_text:
    ref_text = teks_terdeteksi if teks_terdeteksi else "Halo semuanya, ayo kita bermain bersama!"

print("🧠 Memuat F5-TTS ke GPU RTX 3050...")
if os.path.exists(INDO_CKPT):
    print("   -> Menggunakan bobot Bahasa Indonesia (f5_tts_indo_v2.pt)")
    tts = F5TTS(model="F5TTS_v1_Base", ckpt_file=INDO_CKPT)
else:
    print("   -> Menggunakan bobot standar (F5TTS_v1_Base)")
    tts = F5TTS(model="F5TTS_v1_Base")

kalimat_tes = "Halo Master! Suara Miong sekarang sudah berlogat Indonesia, siap menemani eksperimen!"
speed = 0.90

while True:
    print(f"\n🔊 Mencoba generate dengan speed = {speed} ...")
    wav, sr, _ = tts.infer(
        ref_file=abs_output,
        ref_text=ref_text,
        gen_text=kalimat_tes,
        nfe_step=16,
        speed=speed
    )
    sd.play(wav, sr)
    sd.wait()

    print("Opsi: [angka speed baru, misal 0.85 / 1.0] | [t = ganti teks tes] | [ok = simpan]")
    pilih = input("Pilihanmu: ").strip()
    if pilih.lower() == "ok":
        break
    elif pilih.lower() == "t":
        baru = input("Masukkan kalimat tes baru: ").strip()
        if baru:
            kalimat_tes = baru
    else:
        try:
            speed = float(pilih)
        except ValueError:
            print("⚠️ Masukkan angka valid (misal 0.85), 't', atau 'ok'.")

data = load_voices()
data["profiles"][nama_profil] = {
    "ref_audio": rel_output,
    "ref_text": ref_text,
    "speed": speed
}
data["active"] = nama_profil
save_voices(data)
print(f"\n✅ Profil '{nama_profil}' berhasil disimpan & diaktifkan di voices/voices.json!")
