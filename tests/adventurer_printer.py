"""Distinct read-only Adventurer wire fixture; deliberately not the C5 mock."""
import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nAdventurer fixture").decode("ascii")


class AdventurerReadOnlyServer:
    SERIAL = "ADV-SN-5M"
    CODE = "ADV-CODE-5M"

    def __init__(self):
        self.requests = []
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                fixture.requests.append((self.path, body))
                if body.get("serialNumber") != fixture.SERIAL or body.get("checkCode") != fixture.CODE:
                    self.reply({"code": 7, "message": "Adventurer auth rejected"})
                    return
                if self.path == "/detail":
                    self.reply({"code": 0, "data": {"detail": {
                        "modelName": "Adventurer 5M Pro", "pid": 0x0023,
                        "status": "ready", "nozzleTemp": 24,
                    }}})
                elif self.path == "/gcodeList":
                    self.reply({"code": 0, "fileList": ["adv-part.gcode"],
                                "gcodeListDetail": [{"gcodeFileName": "adv-part.gcode",
                                    "printingTime": 321, "totalFilamentWeight": 4.25}]})
                elif self.path == "/gcodeThumb":
                    if body.get("fileName") != "adv-part.gcode":
                        self.reply({"code": 5, "message": "file not found"})
                    else:
                        self.reply({"code": 0, "imageData": PNG})
                else:
                    self.reply({"code": 404, "message": "unknown read route"})

            def reply(self, payload):
                data = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()
