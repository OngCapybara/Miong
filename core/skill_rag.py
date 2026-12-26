import json
import re
from pathlib import Path

# Normalisasi istilah yang sering salah didengar STT/Whisper
ALIASES = {
    "aihackbins": ["ai hack beans", "ai hack bins", "hack beans", "hackbins", "aihack"],
    "iothackbot": ["iot hack bot", "iot bot", "hackbot"],
    "sqlmap": ["sql map", "sequel map", "es qi el map", "sqli"],
    "sqli": ["sql injection", "es qi el i", "sequel injection", "union based", "blind sqli"],
}


def _normalisasi(teks: str) -> str:
    t = teks.lower()
    for target, varian_list in ALIASES.items():
        for v in varian_list:
            t = t.replace(v, target)
    return re.sub(r"[^a-z0-9\s_/-]", " ", t)


def _token(teks: str) -> set[str]:
    return {w for w in _normalisasi(teks).split() if len(w) >= 3}


class SkillRAG:
    def __init__(self, base_dir: str = "workspaces"):
        self.base_dir = Path(base_dir)
        self._cache: dict[str, list[dict]] = {}

    def _muat_workspace(self, mode: str) -> list[dict]:
        skills_dir = self.base_dir / mode / "skills"
        if not skills_dir.exists():
            return []

        chunks: list[dict] = []

        # 1. Baca semua file .md (selain overview.md karena sudah masuk system_context)
        for md_path in skills_dir.rglob("*.md"):
            if md_path.name.lower() == "overview.md":
                continue
            try:
                isi = md_path.read_text(encoding="utf-8", errors="ignore").strip()
            except Exception:
                continue
            if not isi:
                continue

            bagian = re.split(r"(?=^##\s+)", isi, flags=re.MULTILINE)
            sumber = str(md_path.relative_to(skills_dir))
            for b in bagian:
                b = b.strip()
                if len(b) < 20:
                    continue
                chunks.append({
                    "source": sumber,
                    "text": b[:600],
                    "tokens": _token(f"{sumber} {b}"),
                })

        # 2. Baca file .txt di dalam folder references/ (contoh: sqlmap-help-hh.txt)
        for txt_path in skills_dir.rglob("*.txt"):
            if "references" not in txt_path.parts:
                continue
            try:
                isi = txt_path.read_text(encoding="utf-8", errors="ignore").strip()
            except Exception:
                continue
            if not isi:
                continue

            sumber = str(txt_path.relative_to(skills_dir))
            # Pecah per paragraf/blok kosong agar tetap ringan & hemat token
            for b in re.split(r"\n\s*\n", isi):
                b = b.strip()
                if len(b) < 20:
                    continue
                chunks.append({
                    "source": sumber,
                    "text": b[:600],
                    "tokens": _token(f"{sumber} {b}"),
                })

        # 3. Baca data/cases.json jika ada (contoh: repo AIHACKBins)
        for json_path in skills_dir.rglob("cases.json"):
            try:
                data = json.loads(json_path.read_text(encoding="utf-8", errors="ignore"))
                items = data if isinstance(data, list) else data.get("cases", data.get("records", []))
            except Exception:
                continue

            sumber_root = json_path.parent.parent.name
            for item in items:
                if not isinstance(item, dict):
                    continue
                judul = str(item.get("title") or item.get("name") or item.get("id") or "")
                kategori = str(item.get("category") or item.get("assessment_targets") or "")
                langkah = str(item.get("test_steps") or item.get("description") or "")
                ringkas = f"[{sumber_root}] {judul}\nTarget: {kategori}\nLangkah: {langkah}".strip()
                if len(ringkas) < 15:
                    continue
                chunks.append({
                    "source": f"{sumber_root}/cases.json",
                    "text": ringkas[:600],
                    "tokens": _token(f"{sumber_root} {judul} {kategori} {langkah}"),
                })

        return chunks

    def cari(self, mode: str, query: str, top_k: int = 2, max_chars: int = 900) -> str:
        if not mode or mode == "normal":
            return ""

        if mode not in self._cache:
            self._cache[mode] = self._muat_workspace(mode)

        chunks = self._cache[mode]
        if not chunks:
            return ""

        q_tokens = _token(query)
        if not q_tokens:
            return ""

        scored = []
        for ch in chunks:
            irisan = q_tokens.intersection(ch["tokens"])
            if irisan:
                scored.append((len(irisan), ch))

        if not scored:
            return ""

        scored.sort(key=lambda x: x[0], reverse=True)
        hasil = []
        total = 0
        for _, ch in scored[:top_k]:
            blok = f"--- Sumber: {ch['source']} ---\n{ch['text']}"
            if total + len(blok) > max_chars:
                break
            hasil.append(blok)
            total += len(blok)

        if not hasil:
            return ""

        return (
            "[REFERENSI SKILL DITEMUKAN - LANGSUNG JAWAB PAKAI DATA INI, TANPA BASA-BASI]\n"
            + "\n\n".join(hasil)
        )
    
    def refresh(self, mode: str | None = None):
        if mode:
            self._cache.pop(mode, None)
        else:
            self._cache.clear()