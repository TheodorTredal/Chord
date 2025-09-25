from __future__ import annotations
from typing import List

import Pyro5.api
import Pyro5.errors
import logging as log
import hashlib
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
    after_log,
)

from chord_logger import ChordLogger


@Pyro5.api.expose
class ChordNode:
    def __init__(self, ip: str, port: int, id: int, m: int):
        self.ip: str = ip
        self.port: int = port
        self.m: int = m

        self.id: int = id
        self.successor: ChordNode | None = None
        self.finger_table: List[ChordNode | None] = [None] * (self.m + 1)
        self.storage = {}

        self.logger = ChordLogger(
            self, f"/mnt/users/imo059/chord_logs/chord_log-{self.id}.log"
        )

    def get_id(self) -> int:
        return self.id

    def get_successor(self) -> ChordNode | None:
        return self.successor

    def get_endpoint(self) -> str:
        return f"{self.ip}:{self.port}"

    def get_ip(self) -> str:
        return self.ip

    def get_port(self) -> int:
        return self.port

    def fix_fingers(self):
        for i in range(1, self.m + 1):
            id = (self.id + 2 ** (i - 1)) % (2**self.m)
            self.finger_table[i] = self.find_successor(id)
        self.logger.fix_fingers()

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

    def closest_preceding_node(self, id: int) -> ChordNode | None:
        for i in range(self.m, 0, -1):
            finger = self.finger_table[i]
            if not finger:
                continue
            finger._pyroClaimOwnership()
            successor_id = finger.get_id()

            within = False
            if self.id < id:
                within = successor_id > self.id and successor_id < id
            else:
                within = successor_id > self.id or successor_id < id

            if within:
                return finger

        return None

    @retry(
        stop=stop_after_attempt(10),
        wait=wait_exponential(multiplier=2, min=0.025, exp_base=1, max=30.0),
        retry=retry_if_exception_type(
            (
                Pyro5.errors.SecurityError,
                Pyro5.errors.PyroError,
                Pyro5.errors.CommunicationError,
                Pyro5.errors.ProtocolError,
                ConnectionRefusedError,
                Pyro5.errors.ConnectionClosedError,
            )
        ),
        before_sleep=before_sleep_log(log.getLogger(__name__), log.WARNING),
        after=after_log(log.getLogger(__name__), log.INFO),
    )
    def find_successor(self, id: int) -> ChordNode | None:
        self.logger.check_key(id)
        log.info(f"{self.id} checking {id}...")
        if not self.successor:
            log.error(f"Node {self.id} does not have a successor")
            return None
        self.successor._pyroClaimOwnership()

        successor_id = self.successor.get_id()

        within = False
        if self.id < successor_id:
            within = id > self.id and id <= successor_id
        else:
            within = id > self.id or id <= successor_id

        # ID within successor
        if within:
            self.logger.found_successor(id, successor_id)
            log.info(f"{successor_id} is the onwner of {id}")
            return self.successor

        # Find the highest predecessor
        closest_node = self.closest_preceding_node(id)
        if closest_node:
            closest_node_id = closest_node.get_id()
            self.logger.passing_successor_check(id, closest_node_id)
            log.info(
                f"{closest_node_id} is the closest node to {id}. Passing search to {closest_node_id}"
            )
            return closest_node.find_successor(id)

        self.logger.passing_successor_check(id, successor_id)
        log.info(
            f"{successor_id} is not the onwner of {id}. Passing search to {successor_id}"
        )
        return self.successor.find_successor(id)
