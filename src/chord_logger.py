from __future__ import annotations
import json
import time
import os
from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from chord_node import ChordNode


class ChordLogger:
    def __init__(self, node: ChordNode, log_file: str):
        self.node = node
        self.log_file = log_file

    def log_event(self, event_type, **kwargs):
        event = {
            "timestamp": time.time(),
            "node_id": self.node.id,
            "event": event_type,
            **kwargs,
        }
        log_dir = os.path.dirname(self.log_file)
        os.makedirs(log_dir, exist_ok=True)

        with open(self.log_file, "a") as f:
            f.write(json.dumps(event) + "\n")

    def log_node_status(self):
        if not self.node.successor:
            self.log_event(
                "status",
                successor="None",
                num_keys=len(self.node.storage),
                storage=self.node.storage,
            )
            return

        self.node.successor._pyroClaimOwnership()
        self.log_event(
            "status",
            successor=self.node.successor.get_id(),
            num_keys=len(self.node.storage),
            storage=self.node.storage,
            m=self.node.m,
        )

    def log_client_request(self, request, key=None):
        if key:
            self.log_event("client_request", request=request, key=key)
        else:
            self.log_event("client_request", request=request)

    def check_key(self, key):
        self.log_event("check_key", key=key)

    def found_successor(self, key, successor_id):
        self.log_event("found_successor", key=key, successor_id=successor_id)

    def passing_successor_check(self, key, successor_id):
        self.log_event("passing_successor_check", key=key, successor_id=successor_id)

    def insert_value(self, key, value):
        self.log_event("insert_key", key=key, value=value)

    def get_value(self, key, value):
        self.log_event("get_key", key=key, value=value)

    def fix_fingers(self):
        finger_table: List[str] = []
        for finger in self.node.finger_table[1:]:
            if not finger:
                finger_table.append("None")
                continue
            finger._pyroClaimOwnership()
            finger_id = finger.get_id()
            finger_table.append(str(finger_id))

        self.log_event("fix_fingers", finger_table=finger_table)
