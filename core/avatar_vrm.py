import asyncio
import json
import threading
import functools
from http.server import HTTPServer, SimpleHTTPRequestHandler
import websockets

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
        handler = functools.partial(SimpleHTTPRequestHandler, directory="avatar_ui")
        handler.log_message = lambda *args, **kwargs: None
        HTTPServer(("127.0.0.1", port), handler).serve_forever()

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
