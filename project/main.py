import sys
import hashlib
import xmlrpc.client
import logging as log

from threading import Thread
from xmlrpc.server import SimpleXMLRPCServer
from chord_node import ChordNode
from time import sleep


def main():
    print("running")
    endpoint = sys.argv[1]
    m = int(sys.argv[2])
    successor_endpoint = sys.argv[3]
    ip, port = endpoint.split(":")
    port = int(port)

    # Hash ip and port to avoid collisions if the same node is used twice
    hash = hashlib.sha1(endpoint.encode()).hexdigest()
    id = int(hash, 16) % (2**m)

    node = ChordNode(ip=ip, port=port, id=id, m=m)
    print(f"Node initialized: {endpoint}")

    server = SimpleXMLRPCServer(("0.0.0.0", port), allow_none=True)
    server.register_instance(node)

    server_thread = Thread(target=server.serve_forever)
    server_thread.daemon = True
    server_thread.start()

    print(f"Server started on {endpoint}")
    sleep(1)

    try:
        other_node = xmlrpc.client.ServerProxy(f"http://{successor_endpoint}")
        print(f"{node.id} -> {other_node.get_id()}")
    except Exception as e:
        log.error(f"Failed to connect to {successor_endpoint}: {e}")

    while True:
        sleep(1)

    # node.join(other_node)


if __name__ == "__main__":
    main();
