import os
import glob
import chromadb

class MemoryRAG:
    def __init__(self, folder="memory"):
        sections = []
        for filepath in glob.glob(f"{folder}/*.md"):
            with open(filepath, "r", encoding="utf-8") as f:
                for part in f.read().split("## "):
                    if part.strip():
                        sections.append(f"[{os.path.basename(filepath)}]\n{part.strip()}")

        self.chroma = chromadb.Client()
        self.collection = self.chroma.create_collection("memori_miong")
        if sections:
            self.collection.add(documents=sections, ids=[f"doc_{i}" for i in range(len(sections))])

    def cari(self, query: str, n_results: int = 2) -> str:
        if self.collection.count() == 0:
            return ""
        hasil = self.collection.query(query_texts=[query], n_results=n_results)
        return "\n\n".join(hasil["documents"][0])
