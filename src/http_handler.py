import json
from http.server import BaseHTTPRequestHandler
import logging as log

from chord_node import ChordNode
from Pyro5 import api


class HTTPHandler(BaseHTTPRequestHandler):
    def __init__(self, node: ChordNode, *args, **kwargs):
        self.node = node
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == "/status":
            self.get_status()
        elif self.path.startswith("/storage/"):
            try:
                key = self.path.split("/storage/")[1]
                self.get_storage(key)
            except (ValueError, IndexError):
                self.send_error(400, "Invalid key format")
        elif self.path == "/network":
            self.get_network()
        else:
            self.send_error(404, "Not Found")

    def do_PUT(self):
        if self.path.startswith("/storage/"):
            try:
                key = self.path.split("/storage/")[1]
                self.put_storage(key)
            except (ValueError, IndexError):
                self.send_error(400, "Invalid key format")
        elif self.path == "/fix_fingers":
            self.put_fix_fingers()
        elif self.path == "/successor":
            self.put_successor()
        else:
            self.send_error(404, "Not Found")

    def get_status(self):
        self.node.logger.log_client_request("get_status")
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

    def get_storage(self, raw_key: str):
        key = self.node.hash_key(raw_key)
        self.node.logger.log_client_request("get_storage", key)

        successor = self.node.find_successor(key)
        if not successor:
            self.send_error(400, f"Couldn't find owner of key '{key}'")
            return

        value = successor.get_value(key)
        if value is None:
            self.send_error(404, f"Couldn't find key '{key}'")
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(value.encode("utf-8"))

    def get_network(self):
        self.node.logger.log_client_request("get_network")
        self.node.successor._pyroClaimOwnership()

        neighbours = set()
        for finger in self.node.finger_table[1:]:
            if finger:
                finger._pyroClaimOwnership()
                ip = finger.get_ip()
                port = finger.get_port()
                neighbours.add(f"{ip}:{port + 1}")

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(list(neighbours)).encode())

    def put_storage(self, raw_key: str):
        key = self.node.hash_key(raw_key)
        self.node.logger.log_client_request("put_storage", key)

        content_length = int(self.headers.get("Content-Length", 0))
        if not content_length:
            self.send_error(400, "Empty request body")
            return

        body = self.rfile.read(content_length)
        try:
            value = body.decode("utf-8").strip()
        except UnicodeDecodeError:
            self.send_error(400, "Invalid UTF-8 encoding")
            return

        successor = self.node.find_successor(key)
        if not successor:
            self.send_error(400, f"Couldn't find owner of key '{key}'")
            return

        successor.insert_value(key, value)

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(value.encode("utf-8"))

    def put_successor(self):
        content_length = int(self.headers.get("Content-Length", 0))
        if not content_length:
            self.send_error(400, "Empty request body")
            return

        body = self.rfile.read(content_length)
        try:
            successor_endpoint = body.decode("utf-8").strip()
        except UnicodeDecodeError:
            self.send_error(400, "Invalid UTF-8 encoding")
            return

        successor_id = self.node.hash_key(successor_endpoint)

        # Connect to successor
        try:
            successor_uri = f"PYRO:chord.node.{successor_id}@{successor_endpoint}"
            other_node = api.Proxy(successor_uri)

            log.info(f"{self.node.id} -> {other_node.get_id()}")
            self.node.successor = other_node
        except Exception as e:
            log.error(f"Failed to connect to {successor_endpoint}: {e}")

        self.node.logger.log_node_status()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()

    def put_fix_fingers(self):
        self.node.fix_fingers()

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()


def create_handler(node: ChordNode):
    def handler(*args, **kwargs):
        return HTTPHandler(node, *args, **kwargs)

    return handler
