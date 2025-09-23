import json
from http.server import BaseHTTPRequestHandler

from chord_node import ChordNode


class HTTPHandler(BaseHTTPRequestHandler):
    def __init__(self, node: ChordNode, *args, **kwargs):
        self.node = node
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == "/status":
            self.status()
        elif self.path.startswith("/key/"):
            try:
                key = int(self.path.split("/key/")[1])
                self.key(key)
            except (ValueError, IndexError):
                self.send_error(400, "Invalid key format")
        else:
            self.send_error(404, "Not Found")

    def status(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        if self.node.successor:
            successor_id = self.node.successor.get_id()
        else:
            successor_id = "none"

        status = {
            "endpoint": f"{self.node.ip}:{self.node.port}",
            "id": self.node.id,
            "m": self.node.m,
            "status": "running",
            "successor": successor_id,
        }
        self.wfile.write(json.dumps(status).encode())

    def key(self, key: int):
        owner = self.node.find_successor(key)
        if not owner:
            self.send_error(400, f"Couldn't find owner of key '{key}'")
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        status = {
            "key": key,
            "id": owner.get_id(),
        }
        self.wfile.write(json.dumps(status).encode())


def create_handler(node: ChordNode):
    def handler(*args, **kwargs):
        return HTTPHandler(node, *args, **kwargs)

    return handler
