import hashlib
import logging as log
import sys
from http.server import HTTPServer
from time import sleep
from threading import Thread

from Pyro5 import api

from chord_node import ChordNode
from log import init_logger
from http_handler import create_handler


def start_pyro(node: ChordNode, port: int):
    daemon = api.Daemon("0.0.0.0", port=port)
    uri = daemon.register(node, f"chord.node.{node.id}")

    server_thread = Thread(target=daemon.requestLoop)
    server_thread.daemon = True
    server_thread.start()
    return daemon, uri


def start_http(port: int, node: ChordNode):
    handler = create_handler(node)
    http_server = HTTPServer(("0.0.0.0", port), handler)

    server_thread = Thread(target=http_server.serve_forever)
    server_thread.daemon = True
    server_thread.start()


def main():
    init_logger()
    log.info("Python script started.")
    endpoint = sys.argv[1]
    m = int(sys.argv[2])
    successor_endpoint = sys.argv[3]
    ip, port = endpoint.split(":")
    port = int(port)

    # Hash ip and port to avoid collisions if the same node is used twice
    hash = hashlib.sha1(endpoint.encode()).hexdigest()
    id = int(hash, 16) % (2**m)

    # Calculate successor id
    hash = hashlib.sha1(successor_endpoint.encode()).hexdigest()
    successor_id = int(hash, 16) % (2**m)

    # Setup chord node
    node = ChordNode(ip=ip, port=port, id=id, m=m)
    log.info(f"Node initialized: id:{id}, m:{m}")

    # Start pyro server
    try:
        daemon, uri = start_pyro(node, port)
        log.info(f"Pyro server started: {uri}")
    except Exception as e:
        log.error(f"Failed to start pyro server for {endpoint}: {e}")

    # Start HTTP server
    try:
        start_http(port + 1, node)
        log.info(f"HTTP server started: {ip}:{port + 1}")
    except Exception as e:
        log.error(f"Failed to start HTTP server for {endpoint}: {e}")

    # Wait for all the nodes to start
    sleep(5)

    # Connect to successor
    try:
        successor_uri = f"PYRO:chord.node.{successor_id}@{successor_endpoint}"
        other_node = api.Proxy(successor_uri)

        log.info(f"{node.id} -> {other_node.get_id()}")
        node.successor = other_node
    except Exception as e:
        log.error(f"Failed to connect to {successor_endpoint}: {e}")

    node.logger.log_node_status()

    while True:
        sleep(1)


if __name__ == "__main__":
    main()
