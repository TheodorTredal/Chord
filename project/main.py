import sys
import hashlib
import xmlrpc.client
import logging as log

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
    id = int(hash, 16) % 2^m

    node = ChordNode(ip=ip, port=port, id=id, m=m)
    server = SimpleXMLRPCServer(("0.0.0.0", port))
    server.register_instance(node)
    server.serve_forever()

    other_node = xmlrpc.client.ServerProxy(successor_endpoint)
    if not other_node:
        log.error(f"Failed to connect to {successor_endpoint}")
        exit(1)

    # node.join(other_node)

    sleep(3)
    print(f"{node.id} -> {other_node.id}")

if __name__ == "__main__":
    main();
