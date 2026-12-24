import os
import glob
import json
import re
import time
import queue
import threading
import numpy as np
import sounddevice as sd
from f5_tts.api import F5TTS

class MouthTTS:
    def __init__(self, avatar=None, cfg_path="voices/voices.json", ckpt_path="voices/model_indo/f5_tts_indo_v2.pt"):
        self.avatar = avatar
        self.profil = self._muat_profil(cfg_path)
        self.tts = F5TTS(model="F5TTS_v1_Base", ckpt_file=ckpt_path, device="cuda")
        self.text_q = queue.Queue()
        self.audio_q = queue.Queue()
        self.pending_action = None

        threading.Thread(target=self._render_worker, daemon=True).start()
        threading.Thread(target=self._play_worker, daemon=True).start()

    def _muat_profil(self, cfg_path):
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            aktif = data.get("active", "rem_voice")
            if aktif in data.get("profiles", {}):
                return data["profiles"][aktif]
        return {
            "ref_audio": "voices/rem_voice.wav",
            "ref_text": "Rem adalah karakter dari anime Re Zero yang bekerja sebagai pelayan kembar di kediaman Roswaal bersama kakaknya, Ram.",
            "speed": 0.9
        }

    def set_aksi_berikutnya(self, aksi: str):
        self.pending_action = aksi

    def _bersihkan(self, teks: str) -> str:
        vrma_names = [os.path.splitext(os.path.basename(f))[0] for f in glob.glob("avatar_ui/animations/*.vrma")]
        if vrma_names:
            pattern = r'\b(?:' + '|'.join(re.escape(n) for n in vrma_names) + r')\b'
            teks = re.sub(pattern, '', teks, flags=re.IGNORECASE)
        teks = teks.replace("=", " sama dengan ").replace("×", " kali ").replace("*", " kali ").replace("+", " tambah ")
        teks = re.sub(r',\s*(?=(?:master|ong)\b)', ' ', teks, flags=re.IGNORECASE)
        teks = re.sub(r'[^a-zA-Z0-9\s.,!?-]', '', teks)
        return re.sub(r'\s+', ' ', teks).strip()

    def tambah_kalimat(self, kalimat: str):
        bersih = self._bersihkan(kalimat)
        if bersih:
            aksi = self.pending_action
            self.pending_action = None
            self.text_q.put((bersih, aksi))

    def _render_worker(self):
        while True:
            kalimat, aksi = self.text_q.get()
            try:
                wav, sr, _ = self.tts.infer(
                    ref_file=self.profil["ref_audio"],
                    ref_text=self.profil["ref_text"],
                    gen_text=kalimat + " , ,",
                    nfe_step=8,
                    speed=self.profil["speed"],
                    cross_fade_duration=0.05
                )
                pad_1_detik = np.zeros(int(sr * 0.2), dtype=wav.dtype)
                wav_padded = np.concatenate([wav, pad_1_detik])
                self.audio_q.put((wav_padded, sr, aksi))
            except Exception as e:
                print(f"⚠️ [MouthTTS] Gagal render '{kalimat}': {e}")
            finally:
                self.text_q.task_done()

    def _play_worker(self):
        while True:
            wav, sr, aksi = self.audio_q.get()
            try:
                if self.avatar and aksi:
                    durasi_detik = max(3.5, len(wav) / float(sr))
                    self.avatar.kirim_json({
                        "type": "action",
                        "action": aksi,
                        "duration": round(durasi_detik, 2)
                    })

                sd.play(wav, sr, blocksize=4096)

                if self.avatar:
                    chunk_size = int(sr * 0.03)
                    for i in range(0, len(wav), chunk_size):
                        potongan = wav[i:i + chunk_size]
                        rms = float(np.sqrt(np.mean(potongan ** 2)))
                        mulut = min(1.0, rms * 14.0)
                        self.avatar.kirim_state(
                            mouth=mulut,
                            expression="happy" if mulut > 0.05 else "neutral"
                        )
                        time.sleep(0.03)
                    self.avatar.kirim_state(mouth=0.0, expression="neutral")

                sd.wait()
            finally:
                self.audio_q.task_done()

    def tunggu_selesai(self):
        self.text_q.join()
        self.audio_q.join()