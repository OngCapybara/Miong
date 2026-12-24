import time
from core.memory_rag import MemoryRAG
from core.ears_stt import EarsSTT
from core.mouth_tts import MouthTTS
from core.brain_llm import BrainLLM
from core.avatar_vrm import AvatarVRM
from core.eyes_cam import EyesCam

def main():
    print("1/4 Memuat C++ RAG & C++ Kamera Logitech C920...")
    rag = MemoryRAG("memory")
    cam = EyesCam(cam_idx=2)  # Ganti ke 0 jika Logitech C920 ada di /dev/video0

    print("2/4 Memuat telinga (Whisper)...")
    ears = EarsSTT("small")

    avatar = None
    mouth = None
    brain = None

    def handle_ui_command(data: dict):
        cmd = data.get("cmd")
        if cmd == "start_rec":
            print("\n🎙️  [Web UI] Miong mendengarkan...")
            ears.mulai_rekam()
        elif cmd == "stop_rec":
            pakai_cam = bool(data.get("cam", False))
            ucapan = ears.stop_dan_transkrip()
            if not ucapan:
                avatar.kirim_json({"type": "status", "text": "⚠️ Suara tidak terdengar jelas, coba lagi ya Master."})
                return
            print(f"Master: {ucapan}")
            avatar.kirim_json({"type": "status", "text": f"🧠 Miong berpikir: \"{ucapan}\""})
            brain.pikir_dan_bicara(ucapan, mouth, pakai_kamera=pakai_cam)
            avatar.kirim_json({"type": "status", "text": "🟢 Miong Siap! Klik tombol di bawah untuk bicara."})
        elif cmd == "quick_look":
            print("\n👁️  [Web UI] Master meminta Miong melihat kamera...")
            avatar.kirim_json({"type": "status", "text": "👁️ Miong sedang melihatmu lewat kamera..."})
            brain.pikir_dan_bicara("Lihat aku dan apa yang ada di depanku sekarang, lalu komentari dengan ceria!", mouth, pakai_kamera=True)
            avatar.kirim_json({"type": "status", "text": "🟢 Miong Siap! Klik tombol di bawah untuk bicara."})

    print("3/4 Menyalakan Server Avatar 3D & Web UI...")
    avatar = AvatarVRM(http_port=8765, ws_port=8766, on_command=handle_ui_command)
    mouth = MouthTTS(avatar=avatar)
    brain = BrainLLM(rag, avatar=avatar, cam=cam)

    print("\n✅ Miong 3D VTuber + Vision + C++ Engine siap! Buka http://localhost:8765 di browser.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nSampai jumpa Master!")

if __name__ == "__main__":
    main()
