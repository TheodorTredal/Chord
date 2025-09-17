import sys
import hashlib
import xmlrpc.client

from xmlrpc.server import SimpleXMLRPCServer
from chord_node import ChordNode


def main():
    ip = sys.argv[1]
    port = int(sys.argv[2])
    m = int(sys.argv[3])
    successor_ip_port = sys.argv[4]

    hash = hashlib.sha1(ip.encode()).hexdigest()
    id = int(hash, 16) % 2^m

    node = ChordNode(ip=ip, port=port, id=id, m=m)
    server = SimpleXMLRPCServer(("0.0.0.0", port))
    server.register_instance(node)
    server.serve_forever()

    if not successor_ip_port:
        node.create()

    else:
        other_node = xmlrpc.client.ServerProxy(successor_ip_port)
        node.join(other_node)

if __name__ == "__main__":
    main();
