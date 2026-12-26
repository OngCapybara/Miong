import re
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS

# Kata pemicu agar web search cuma jalan saat benar-benar diminta
KATA_SEARCH = [
    "cari di internet", "cariin di internet", "browsing", "googling",
    "searching", "cari online", "info terbaru", "berita terbaru", "cve terbaru",
]

# Kata pemicu untuk otomatis membaca URL dari workspaces/<mode>/notes/target.md
KATA_TARGET_FILE = [
    "web ini", "target ini", "url ini", "buka target", "cek target",
    "cek web", "akses web", "lihat web",
]


def ada_url(teks: str) -> str | None:
    match = re.search(r"https?://[^\s'\"<>]+", teks)
    return match.group(0) if match else None


def ambil_url_dari_target(mode: str) -> str | None:
    target_file = Path("workspaces") / mode / "notes" / "target.md"
    if not target_file.exists():
        return None
    isi = target_file.read_text(encoding="utf-8", errors="ignore")
    return ada_url(isi)


def perlu_search(teks: str) -> bool:
    t = teks.lower()
    return any(k in t for k in KATA_SEARCH)


def _bersihkan_query(teks: str) -> str:
    t = teks.lower()
    for k in KATA_SEARCH:
        t = t.replace(k, "")
    return re.sub(r"\s+", " ", t).strip() or teks.strip()


def cari_web(query: str, max_results: int = 3, max_chars: int = 900) -> str:
    q = _bersihkan_query(query)
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(q, max_results=max_results))
        if not results:
            return ""

        baris = []
        total = 0
        for r in results:
            judul = r.get("title", "").strip()
            isi = r.get("body", "").strip()
            url = r.get("href", "").strip()
            blok = f"- {judul}: {isi} ({url})"
            if total + len(blok) > max_chars:
                break
            baris.append(blok)
            total += len(blok)

        return (
            "[HASIL PENCARIAN WEB - LANGSUNG JAWAB PAKAI DATA INI, TANPA BASA-BASI]\n"
            + "\n".join(baris)
        )
    except Exception as e:
        print(f"⚠️ [WebTool] Gagal search: {e}")
        return ""


def fetch_url(url: str, max_chars: int = 900, timeout: int = 8) -> str:
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (Miong-Assistant)"},
        )
        server = resp.headers.get("Server", "-")
        powered = resp.headers.get("X-Powered-By", "-")
        ctype = resp.headers.get("Content-Type", "-")

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        teks_bersih = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
        potongan_teks = teks_bersih[: max_chars - 180]

        return (
            f"[HASIL FETCH URL - {url} - LANGSUNG JAWAB PAKAI DATA INI, TANPA BASA-BASI]\n"
            f"Status: {resp.status_code} | Server: {server} | X-Powered-By: {powered} | Type: {ctype}\n"
            f"Cuplikan Isi: {potongan_teks}"
        )
    except Exception as e:
        print(f"⚠️ [WebTool] Gagal fetch {url}: {e}")
        return f"[HASIL FETCH URL GAGAL - {url}]: {e}"


def proses_otomatis(pesan: str, mode: str = "normal") -> str:
    url = ada_url(pesan)
    if url:
        print(f"🌐 [WebTool] Fetching URL: {url}")
        return fetch_url(url)

    t = pesan.lower()
    if mode != "normal" and any(k in t for k in KATA_TARGET_FILE):
        url_target = ambil_url_dari_target(mode)
        if url_target:
            print(f"🌐 [WebTool] Fetching URL dari target.md: {url_target}")
            return fetch_url(url_target)

    if perlu_search(pesan):
        print(f"🌐 [WebTool] Searching web: {pesan}")
        return cari_web(pesan)

    return ""