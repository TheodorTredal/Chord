from __future__ import annotations

import logging as log

class ChordNode:
    def __init__(self, ip: str, port: int , id: int, m: int):
        self.ip: str = ip
        self.port: int = port
        self.m: int = m

        self.id: int = id
        self.successor: ChordNode | None = None
        self.predecessor: ChordNode | None = None
        self.keys = {}

    def get_id(self):
        return self.id

    def create(self):
        self.successor = self

    def join(self, other_node: ChordNode):
        other_node.find_successor(self)

    def find_successor(self, id) -> ChordNode | None:
        if not self.successor:
            log.error(f"Node {self.id} does not have a successor")
            return None

        if id > self.id and id <= self.successor.id:
            return self.successor
        else:
            return self.successor.find_successor(id);
