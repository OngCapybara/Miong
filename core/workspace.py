from pathlib import Path
import logging

BASE_WORKSPACES = Path(__file__).resolve().parent.parent / "workspaces"
ALLOWED_WORKSPACES = {"bug_hunter", "ctf", "crux"}

class IsolatedWorkspace:
    def __init__(self, name: str = "bug_hunter"):
        self.active_name = None
        self.root = None
        self.switch(name)

    def switch(self, name: str) -> str:
        if name not in ALLOWED_WORKSPACES:
            raise ValueError(f"Workspace '{name}' tidak terdaftar! Pilihan: {sorted(ALLOWED_WORKSPACES)}")
        self.active_name = name
        self.root = (BASE_WORKSPACES / name).resolve()
        for sub in ("notes", "scripts", "temp", "skills"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        logging.info(f"[WORKSPACE] Aktif: {self.active_name} ({self.root})")
        return f"Workspace aktif sekarang: {self.active_name}"

    def _safe_path(self, rel_path: str) -> Path:
        target = (self.root / rel_path).resolve()
        if self.root not in target.parents and target != self.root:
            raise PermissionError(f"Akses ditolak: '{rel_path}' di luar workspace '{self.active_name}'!")
        return target

    def list_files(self, sub_dir: str = "") -> list[str]:
        folder = _safe(self._safe_path, sub_dir)
        return [str(p.relative_to(self.root)) for p in folder.rglob("*") if p.is_file()] if folder.exists() else []

    def read_file(self, rel_path: str) -> str:
        return self._safe_path(rel_path).read_text(encoding="utf-8")

    def write_file(self, rel_path: str, content: str, confirm: bool = False) -> str:
        target = self._safe_path(rel_path)
        if not confirm:
            return f"[PERLU IZIN] Tulis {len(content)} karakter ke '{self.active_name}/{rel_path}'?"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        logging.info(f"[WORKSPACE:{self.active_name}] Tulis: {rel_path}")
        return f"Tersimpan di '{self.active_name}/{rel_path}'."
    
    def list_skills(self) -> list[str]:
        skills_dir = self.root / "skills"
        if not skills_dir.exists():
            return []
        return [p.name for p in sorted(skills_dir.glob("*.md"))]

    def load_skill(self, filename: str) -> str:
        target = self._safe_path(f"skills/{filename}")
        return target.read_text(encoding="utf-8") if target.exists() else ""
    
def _safe(fn, arg):
    return fn(arg)