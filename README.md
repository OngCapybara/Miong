Siap, ini versi **`README.md`** yang lebih bersih dan umum tanpa bagian struktur folder:

```markdown
# 🐾 Miong (Model Intelligent Ong)

**Miong** adalah asisten AI 3D VTuber lokal dengan kemampuan **Vision (kamera)**, **Speech-to-Text (Whisper)**, **Voice Cloning Bahasa Indonesia (F5-TTS)**, **RAG berbasis C++**, dan animasi **VRM/VRMA** interaktif di browser—semuanya berjalan 100% lokal di GPU RTX 3050.

## ✨ Fitur Utama
- **Otak LLM + Vision Lokal:** Menggunakan `unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL` via `llama.cpp` server.
- **Fast C++ RAG:** Pencarian memori berbasis file Markdown (`.md`) yang ringan dan cepat tanpa overhead database vektor besar.
- **C++ Camera Capture:** Pengambilan gambar webcam (Logitech C920) via OpenCV V4L2 yang di-encode langsung ke Base64.
- **Speech-to-Text (STT):** Transkripsi suara real-time Bahasa Indonesia menggunakan `faster-whisper` (`small`, `int8` di CPU).
- **Voice Cloning Lokal (TTS):** Sintesis suara Bahasa Indonesia menggunakan `F5-TTS` (`f5_tts_indo_v2.pt`) dengan antrean *producer-consumer* + lip-sync RMS ke avatar.
- **Avatar 3D Interaktif:** Antarmuka web berbasis Three.js, `@pixiv/three-vrm`, dan `@pixiv/three-vrm-animation` yang terhubung via WebSocket.

## 🛠️ Persiapan & Compile C++ Core
Pastikan `g++`, OpenCV (`libopencv-dev`), dan `ffmpeg` sudah terpasang di sistem, lalu compile kedua modul C++:

```bash
g++ -O2 cpp_core/fast_rag.cpp -o cpp_core/fast_rag
g++ -O2 cpp_core/eyes_cam.cpp -o cpp_core/eyes_cam $(pkg-config --cflags --libs opencv4)

```

*(Catatan: Sesuaikan `cam_idx` di `main.py` jika webcam tidak berada di `/dev/video2`.)*

Ini bagian **`README.md`** yang sudah ditambahkan langkah pembuatan `venv` dan instalasi `requirements.txt` (termasuk catatan singkat soal PyTorch/CUDA):

```markdown
## 🚀 Cara Menjalankan

### 1. Setup Virtual Environment & Install Dependensi

Buat virtual environment baru dan install seluruh package yang dibutuhkan:

```bash
cd ~/robot_ai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

```

*(Catatan: Jika `torch` mengalami error kompatibilitas versi CUDA/CPU di perangkatmu, install PyTorch terlebih dahulu sesuai spesifikasi GPU/CPU dari situs resmi PyTorch sebelum menjalankan `pip install -r requirements.txt`.)*

### 2. Jalankan Server AI (`llama.cpp`)

Buka terminal pertama dan aktifkan server `Qwen3-VL-4B`:

```bash
llama serve -hf unsloth/Qwen3-VL-4B-Instruct-GGUF:UD-Q4_K_XL --port 9931 -c 2048 -ngl 24

```

### 3. Jalankan Miong

Buka terminal kedua, aktifkan virtual environment, lalu jalankan `main.py`:

```bash
cd ~/robot_ai
source venv/bin/activate
python main.py

```

### 4. Buka Antarmuka Avatar 3D

Akses melalui browser:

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

```
