# 🐾 Miong (Model Intelligent Ong)

**Miong** adalah asisten AI 3D VTuber lokal dengan kemampuan **Vision (kamera)**, **Speech-to-Text (Whisper)**, **Voice Cloning Bahasa Indonesia (F5-TTS)**, **RAG berbasis C++**, dan animasi **VRM/VRMA** interaktif di browser—berjalan 100% lokal (diuji pada GPU RTX 3050).

## ✨ Fitur Utama
- **LLM & Vision Lokal:** Menggunakan `unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL` melalui server `llama.cpp`.
- **Fast C++ RAG:** Pencarian memori berbasis file Markdown (`.md`) yang ringan dan cepat tanpa *overhead* database vektor.
- **C++ Camera Capture:** Pengambilan gambar webcam via OpenCV V4L2 yang di-*encode* langsung ke Base64.
- **Speech-to-Text (STT):** Transkripsi suara *real-time* Bahasa Indonesia menggunakan `faster-whisper` (`small`, `int8` di CPU).
- **Voice Cloning Lokal (TTS):** Sintesis suara Bahasa Indonesia menggunakan `F5-TTS` (`f5_tts_indo_v2.pt`) dengan antrean *producer-consumer* dan *lip-sync* RMS ke avatar.
- **Avatar 3D Interaktif:** Antarmuka web berbasis Three.js, `@pixiv/three-vrm`, dan `@pixiv/three-vrm-animation` via WebSocket.

## 🛠️ Persiapan & Compile C++ Core
Pastikan `g++`, OpenCV (`libopencv-dev`), dan `ffmpeg` sudah terpasang di sistem, lalu *compile* kedua modul C++:

```bash
g++ -O2 cpp_core/fast_rag.cpp -o cpp_core/fast_rag
g++ -O2 cpp_core/eyes_cam.cpp -o cpp_core/eyes_cam $(pkg-config --cflags --libs opencv4)
```

> **Catatan:** Sesuaikan nilai `cam_idx` di dalam `main.py` jika perangkat webcam tidak berada di `/dev/video2`.

## 🚀 Cara Menjalankan

### 1. Setup Virtual Environment & Dependensi
Buat *virtual environment* baru dan *install* seluruh *package* yang dibutuhkan:

```bash
cd ~/robot_ai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

> **Catatan:** Jika `torch` mengalami kendala kompatibilitas CUDA/CPU, *install* PyTorch terlebih dahulu sesuai spesifikasi perangkat dari [situs resmi PyTorch](https://pytorch.org) sebelum menjalankan `pip install -r requirements.txt`.

### 2. Jalankan Server AI (`llama.cpp`)
Buka terminal pertama dan aktifkan server `Qwen3-VL-4B`:

```bash
> Untuk koteks ringan dan hemat VRAM
llama serve -hf unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL --port 9931 -c 2048 -ngl 24

> Untuk koteks yang lebih besar
llama server \
  -hf unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL \
  --port 9931 \
  -ngl 28 \
  -c 4096 \
  -fa on \
  -ctk q8_0 \
  -ctv q8_0 \
  --jinja
```

### 3. Jalankan Miong
Buka terminal kedua, aktifkan *virtual environment*, lalu jalankan `main.py`:

```bash
cd ~/robot_ai
source venv/bin/activate
python main.py
```

### 4. Buka Antarmuka Avatar 3D
Akses melalui browser di alamat:

```text
http://localhost:8765
```

## 🎙️ Kalibrasi Suara Baru
Untuk memotong sampel suara referensi (`.wav`/`.mp3`) dan menyesuaikan kecepatan bicara F5-TTS:

```bash
python tools/voice_trainer.py
```

## 👤 Pembuat
Dibuat oleh **Ong Azis Saliem (OngCapybara)** — 100% lokal, ringan, dan modular.
