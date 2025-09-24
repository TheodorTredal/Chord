from __future__ import annotations

import Pyro5.api
import logging as log
import hashlib

from chord_logger import ChordLogger


@Pyro5.api.expose
class ChordNode:
    def __init__(self, ip: str, port: int, id: int, m: int):
        self.ip: str = ip
        self.port: int = port
        self.m: int = m

        self.id: int = id
        self.successor: ChordNode | None = None
        self.predecessor: ChordNode | None = None
        self.storage = {}

        self.logger = ChordLogger(
            self, f"/mnt/users/imo059/chord_logs/chord_log-{self.id}.log"
        )

    def get_id(self) -> int:
        return self.id

    def get_successor(self) -> ChordNode | None:
        return self.successor

    def get_predecessor(self) -> ChordNode | None:
        return self.predecessor

    def get_endpoint(self) -> str:
        return f"{self.ip}:{self.port}"

    def insert_value(self, key: int, value: str):
        self.logger.insert_value(key, value)
        self.storage[key] = value

    def get_value(self, key: int) -> str | None:
        value = self.storage.get(key, None)
        self.logger.get_value(key, value)
        return value

    def hash_key(self, key: str) -> int:
        hash = hashlib.sha1(key.encode()).hexdigest()
        return int(hash, 16) % (2**self.m)

    def find_successor(self, id: int) -> ChordNode | None:
        self.logger.check_key(id)
        log.info(f"{self.id} checking {id}...")
        if not self.successor:
            log.error(f"Node {self.id} does not have a successor")
            return None
        self.successor._pyroClaimOwnership()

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
            self.logger.found_successor(id, successor_id)
            log.info(f"{self.id} is the onwner of {id}")
            return self.successor
        else:
            self.logger.passing_successor_check(id, successor_id)
            log.info(
                f"{successor_id} is not the onwner of {id}. Passing search to {successor_id}"
            )
            return self.successor.find_successor(id)
