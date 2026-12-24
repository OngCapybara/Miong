import os
import subprocess

class MemoryRAG:
    def __init__(self, folder="memory", bin_path="./cpp_core/fast_rag"):
        self.folder = folder
        self.bin_path = bin_path
        if not os.path.exists(self.bin_path):
            print(f"⚠️ Binary {self.bin_path} tidak ditemukan, RAG akan mengembalikan teks kosong.")

    def cari(self, query: str, n_results: int = 2) -> str:
        if not query or not os.path.exists(self.bin_path):
            return ""
        try:
            res = subprocess.run(
                [self.bin_path, self.folder, query],
                capture_output=True,
                text=True,
                timeout=3
            )
            return res.stdout.strip()
        except Exception as e:
            print(f"⚠️ Error menjalankan fast_rag: {e}")
            return ""