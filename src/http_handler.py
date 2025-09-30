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
        """
        Handles get requests.
        """
        # Check the path and run the associated function
        if self.path.startswith("/storage/"):
            try:
                key = self.path.split("/storage/")[1]
                self.get_storage(key)
            except (ValueError, IndexError):
                self.send_error(400, "Invalid key format")
        elif self.path == "/network":
            self.get_network()
        # Unknown paths receive a 404
        else:
            self.send_error(404, "Not Found")

    def do_PUT(self):
        """
        Handles put requests.
        """
        # Check the path and run the associated function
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
        # Unknown paths receive a 404
        else:
            self.send_error(404, "Not Found")

    def get_storage(self, raw_key: str):
        """
        Retrieves the value associated with the given key from the DHT.
        Response:
            200 and the value if the value is found
            404 if key can't be found
            400 if process fails
        """
        key = self.node.hash_key(raw_key)

        # Find responsible node
        successor = self.node.find_successor(key)
        if not successor:
            self.send_error(400, f"Couldn't find owner of key '{key}'")
            return

        # Get the value
        value = successor.get_value(raw_key)
        if value is None:
            self.send_error(404, f"Couldn't find key '{key}'")
            return

        # Send response containing the value
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(value.encode("utf-8"))

    def get_network(self):
        """
        Retrieves all known neighbors of a node.
        Response:
            200 and a list of ip:port of each of the nodes
        """
        self.node.successor._pyroClaimOwnership()

        # Get all neighbors
        neighbours = set()
        for finger in self.node.finger_table[1:]:
            if finger:
                finger._pyroClaimOwnership()
                ip = finger.get_ip()
                port = finger.get_port()
                neighbours.add(f"{ip}:{port + 1}")

        # Send response containing the neighbors
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(list(neighbours)).encode())

    def put_storage(self, raw_key: str):
        """
        Inserts a key value pair in the DHT.
        Response:
            200 on successful insertion
            400 if process fails
        """
        key = self.node.hash_key(raw_key)

        content_length = int(self.headers.get("Content-Length", 0))
        if not content_length:
            self.send_error(400, "Empty request body")
            return

        # Get the value from the body
        body = self.rfile.read(content_length)
        try:
            value = body.decode("utf-8").strip()
        except UnicodeDecodeError:
            self.send_error(400, "Invalid UTF-8 encoding")
            return

        # Find responsible node
        successor = self.node.find_successor(key)
        if not successor:
            self.send_error(400, f"Couldn't find owner of key '{key}'")
            return

        # Insert value
        successor.insert_value(raw_key, value)

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(value.encode("utf-8"))

    def put_successor(self):
        """
        Updates the nodes successor.
        Response:
            200 on successful update
            400 if process fails
        """
        content_length = int(self.headers.get("Content-Length", 0))
        if not content_length:
            self.send_error(400, "Empty request body")
            return

        # Get the successor from the body
        body = self.rfile.read(content_length)
        try:
            successor_endpoint = body.decode("utf-8").strip()
        except UnicodeDecodeError:
            self.send_error(400, "Invalid UTF-8 encoding")
            return

        successor_id = self.node.hash_key(successor_endpoint)

        # Try to connect to the successor, and update the nodes successor
        try:
            successor_uri = f"PYRO:chord.node.{successor_id}@{successor_endpoint}"
            other_node = api.Proxy(successor_uri)

            log.info(f"{self.node.id} -> {other_node.get_id()}")
            self.node.successor = other_node
        except Exception as e:
            log.error(f"Failed to connect to {successor_endpoint}: {e}")

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()

    def put_fix_fingers(self):
        """
        Tells a node to update its finger table
        Response:
            200 when node has received the request
        """
        self.node.fix_fingers()

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()


def create_handler(node: ChordNode):
    def handler(*args, **kwargs):
        return HTTPHandler(node, *args, **kwargs)

    return handler
