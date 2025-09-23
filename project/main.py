import hashlib
import logging as log
import sys
import xmlrpc.client
from http.server import HTTPServer
from time import sleep
from threading import Thread
from xmlrpc.server import SimpleXMLRPCServer

from chord_node import ChordNode
from log import init_logger
from http_handler import create_handler


def start_rpc(node, port):
    rpc_server = SimpleXMLRPCServer(("0.0.0.0", port), allow_none=True)
    rpc_server.register_instance(node)

    rpc_server_thread = Thread(target=rpc_server.serve_forever)
    rpc_server_thread.daemon = True
    rpc_server_thread.start()


def start_http(port: int, node: ChordNode):
    handler = create_handler(node)
    http_server = HTTPServer(("0.0.0.0", port), handler)

    http_server_thread = Thread(target=http_server.serve_forever)
    http_server_thread.daemon = True
    http_server_thread.start()


def main():
    init_logger()
    log.info("Python script started.")
    endpoint = sys.argv[1]
    m = int(sys.argv[2])
    successor_endpoint = sys.argv[3]
    ip, port = endpoint.split(":")
    port = int(port)

    global host
    host = endpoint

    # Hash ip and port to avoid collisions if the same node is used twice
    hash = hashlib.sha1(endpoint.encode()).hexdigest()
    id = int(hash, 16) % (2**m)

    # Setup chord node
    node = ChordNode(ip=ip, port=port, id=id, m=m)
    log.info(f"Node initialized: id:{id}, m:{m}")

    # Start RPC server
    try:
        start_rpc(node, port)
        log.info(f"RPC server started: {endpoint}")
    except Exception as e:
        log.error(f"Failed to start RPC server for {endpoint}: {e}")

    # Start HTTP server
    try:
        start_http(port + 1, node)
        log.info(f"HTTP server started: {ip}:{port + 1}")
    except Exception as e:
        log.error(f"Failed to start HTTP server for {endpoint}: {e}")

    sleep(3)

    # Connect to successor
    try:
        other_node = xmlrpc.client.ServerProxy(f"http://{successor_endpoint}")
        log.info(f"{node.id} -> {other_node.get_id()}")
        node.successor = other_node
    except Exception as e:
        log.error(f"Failed to connect to {successor_endpoint}: {e}")

    while True:
        sleep(1)


if __name__ == "__main__":
    main()
