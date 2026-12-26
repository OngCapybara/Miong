import asyncio
import functools
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import websockets
from core.workspace import IsolatedWorkspace

app_state = {
    "mode": "normal",
    "system_context": "",
    "target_url": "",
}

ws_manager = IsolatedWorkspace("bug_hunter")


class MiongHTTPHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Biar terminal tidak penuh log request file statis
        pass

    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length) if length > 0 else b"{}"

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json({"ok": False, "error": "JSON tidak valid"}, 400)
            return

        # 1) Ganti Mode / Kunci Konteks Workspace
        if self.path == "/api/set_mode":
            mode = str(payload.get("mode", "normal")).strip()
            try:
                if mode == "normal":
                    app_state["mode"] = "normal"
                    app_state["system_context"] = ""
                    app_state["target_url"] = ""
                else:
                    ws_manager.switch(mode)
                    skills = ws_manager.load_skill("overview.md")
                    notes_files = ws_manager.list_files("notes")
                    target = (
                        ws_manager.read_file("notes/target.md")
                        if "notes/target.md" in notes_files
                        else ""
                    )

                    app_state["mode"] = mode
                    app_state["system_context"] = (
                        f"[MODE AKTIF: {mode.upper()}]\n"
                        f"Fokus hanya pada workspace '{mode}'.\n"
                        f"{skills}\n"
                        f"{target}\n"
                    )

                print(f"🧭 [MODE] Aktif: {mode}")
                self._send_json({"ok": True, "mode": mode})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 400)
            return

        # 2) Simpan Target URL ke Workspace Aktif
        if self.path == "/api/set_target":
            url = str(payload.get("url", "")).strip()
            ws_name = str(payload.get("workspace", "bug_hunter")).strip()

            if not url.startswith(("http://", "https://")):
                self._send_json(
                    {"ok": False, "error": "URL harus diawali http:// atau https://"},
                    400,
                )
                return

            try:
                ws_manager.switch(ws_name)
                content = f"## Target Aktif\n- URL: {url}\n- Workspace: {ws_name}\n"
                ws_manager.write_file("notes/target.md", content, confirm=True)

                skills = ws_manager.load_skill("overview.md")
                app_state["target_url"] = url
                app_state["mode"] = ws_name
                app_state["system_context"] = (
                    f"[MODE AKTIF: {ws_name.upper()}]\n"
                    f"Fokus hanya pada workspace '{ws_name}'.\n"
                    f"{skills}\n"
                    f"{content}\n"
                )

                print(f"🎯 [TARGET] {ws_name} -> {url}")
                self._send_json({"ok": True, "workspace": ws_name, "url": url})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 400)
            return

        self._send_json({"ok": False, "error": "Endpoint tidak ditemukan"}, 404)


class AvatarVRM:
    def __init__(self, http_port=8765, ws_port=8766, on_command=None):
        self.clients = set()
        self.on_command = on_command
        self.rig_bones = []
        self.rig_expressions = []
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self._run_http, args=(http_port,), daemon=True).start()
        threading.Thread(target=self._run_ws, args=(ws_port,), daemon=True).start()

    def _run_http(self, port):
        handler = functools.partial(MiongHTTPHandler, directory="avatar_ui")
        ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()

    def _run_ws(self, port):
        asyncio.set_event_loop(self.loop)

        async def handler(ws):
            self.clients.add(ws)
            try:
                async for msg in ws:
                    data = json.loads(msg)
                    if data.get("type") == "rig_info":
                        self.rig_bones = data.get("bones", [])
                        self.rig_expressions = data.get("expressions", [])
                        print(f"🦴 [VRM Rig Terbaca] {len(self.rig_bones)} tulang & {len(self.rig_expressions)} ekspresi wajah aktif!")
                    elif self.on_command:
                        threading.Thread(target=self.on_command, args=(data,), daemon=True).start()
            finally:
                self.clients.discard(ws)

        async def start():
            async with websockets.serve(handler, "127.0.0.1", port):
                await asyncio.Future()

        self.loop.run_until_complete(start())

    def kirim_json(self, payload: dict):
        if not self.clients:
            return
        pesan = json.dumps(payload)
        for ws in list(self.clients):
            asyncio.run_coroutine_threadsafe(ws.send(pesan), self.loop)

    def kirim_state(self, mouth: float = 0.0, expression: str = "neutral"):
        self.kirim_json({"type": "mouth", "mouth": round(float(mouth), 3), "expression": expression})