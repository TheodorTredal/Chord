from __future__ import annotations

import Pyro5.api
import logging as log


@Pyro5.api.expose
class ChordNode:
    def __init__(self, ip: str, port: int, id: int, m: int):
        self.ip: str = ip
        self.port: int = port
        self.m: int = m

        self.id: int = id
        self.successor: ChordNode | None = None
        self.predecessor: ChordNode | None = None
        self.keys = {}

    def get_id(self):
        return self.id

    def get_successor(self):
        return self.successor

    def get_predecessor(self):
        return self.predecessor

    def create(self):
        self.successor = self

    def join(self, other_node: ChordNode):
        other_node.find_successor(self)

    def find_successor(self, id) -> ChordNode | None:
        self.successor._pyroClaimOwnership()
        log.info(f"{self.id} checking {id}...")

        if not self.successor:
            log.error(f"Node {self.id} does not have a successor")
            return None

        try:
            successor_id = self.successor.get_id()
        except Exception as e:
            log.error(f"Failed to access {self.id} successor: {e}")
            return None

        within = False
        if self.id < successor_id:
            within = id > self.id and id <= successor_id
        else:
            within = id > self.id or id <= successor_id

        if within:
            log.info(f"{self.id} is the onwner of {id}")
            return self.successor
        else:
            log.info(
                f"{self.id} is not the onwner of {id}. Passing it to {successor_id}"
            )
            return self.successor.find_successor(id)
