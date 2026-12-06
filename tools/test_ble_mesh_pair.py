# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ble-mesh-pair.py's log judgement, and the provisioner cycle patch against pinned ESP-IDF."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ANALYSIS = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("ble_mesh_pair", ANALYSIS / "ble-mesh-pair.py")
pair = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pair)

DUT = [
    b"I (512) EXAMPLE: ESP_BLE_MESH_PROV_REGISTER_COMP_EVT, err_code 0",
    b"I (515) EXAMPLE: ESP_BLE_MESH_NODE_PROV_ENABLE_COMP_EVT, err_code 0",
    b"I (3010) EXAMPLE: ESP_BLE_MESH_NODE_PROV_LINK_OPEN_EVT, bearer PB-ADV",
    b"I (4200) EXAMPLE: ESP_BLE_MESH_NODE_PROV_COMPLETE_EVT",
    b"I (4201) EXAMPLE: net_idx: 0x0000, addr: 0x0005",
    b"I (4900) EXAMPLE: ESP_BLE_MESH_MODEL_OP_APP_KEY_ADD",
    b"I (5300) EXAMPLE: ESP_BLE_MESH_MODEL_OP_MODEL_APP_BIND",
    b"I (5301) EXAMPLE: elem_addr 0x0005, app_idx 0x0000, cid 0xffff, mod_id 0x1000",
    b"I (5900) EXAMPLE: event 0x00, opcode 0x8202, src 0x0001, dst 0x0005",
    b"I (5901) EXAMPLE: ESP_BLE_MESH_GENERIC_SERVER_STATE_CHANGE_EVT",
    b"I (5902) EXAMPLE: onoff 0x01",
]


def stamped(lines):
    return [(float(i), line) for i, line in enumerate(lines)]


class Judgement(unittest.TestCase):
    def test_full_sequence_in_order(self):
        seen, missing = pair.sequence(stamped(DUT), pair.DUT_SEQUENCE, pair.DUT_OPTIONAL_BOOT)
        self.assertIsNone(missing)
        self.assertEqual(seen["onoff_1"], 10.0)

    def test_out_of_order_bind_is_missing(self):
        # Bind printed before the AppKey Add does not satisfy the ordered sequence.
        lines = DUT[:5] + [DUT[6], DUT[7], DUT[5]] + DUT[8:]
        _seen, missing = pair.sequence(stamped(lines), pair.DUT_SEQUENCE, pair.DUT_OPTIONAL_BOOT)
        self.assertEqual(missing, "app_bind")

    def test_missing_boot_lines_fail(self):
        _seen, missing = pair.sequence(stamped(DUT[2:]), pair.DUT_SEQUENCE, pair.DUT_OPTIONAL_BOOT)
        self.assertEqual(missing, "register")

    def test_problems(self):
        found = pair.problems(stamped([b"I (10) EXAMPLE: Initializing...", b"E (20) BLE_MESH: x",
                                       b"I (30) EXAMPLE: ESP_BLE_MESH_NODE_PROV_ENABLE_COMP_EVT, err_code -1",
                                       b"I (40) EXAMPLE: Initializing...", b"Guru Meditation Error: Core  0 panic'ed"]))
        self.assertEqual(found["app_starts"], 2)
        self.assertEqual(len(found["nonzero_err_code"]), 1)
        self.assertEqual(len(found["errors"]), 1)
        self.assertEqual(found["crash"][0], 4.0)

    def test_cycles(self):
        prov = stamped([
            b"I (9000) EXAMPLE: MESHCYC START n=2 gap_ms=100 addr=0x0005",
            b"I (9100) EXAMPLE: MESHCYC 0 SET ok rtt_us=120000 onoff=0 want=0",
            b"I (9300) EXAMPLE: MESHCYC 0 GET ok rtt_us=80000 onoff=1 want=0 MISMATCH",
            b"W (9900) EXAMPLE: MESHCYC 1 SET timeout want=1",
            b"I (9990) EXAMPLE: MESHCYC 1 GET ok rtt_us=90000 onoff=1 want=1",
            b"I (9999) EXAMPLE: MESHCYC DONE n=2 set_ok=1 get_ok=2 lost=1 errors=0 mismatch=1 rtt_min_us=1",
        ])
        dut = stamped([b"x", b"I (1) EXAMPLE: event 0x00, opcode 0x8202, src 0x0001, dst 0x0005",
                       b"I (1) EXAMPLE: ESP_BLE_MESH_GENERIC_SERVER_STATE_CHANGE_EVT", b"I (1) EXAMPLE: onoff 0x00"])
        summary = pair.cycles_summary(prov, dut, 0.0)
        self.assertEqual(summary["done"]["lost"], 1)
        self.assertEqual(summary["messages"], 4)
        self.assertEqual(summary["not_ok"], ["1:SET:timeout"])
        self.assertEqual(summary["rtt"]["GET"]["n"], 2)
        # cycle 0: an acknowledged Set then a disagreeing Get is wrong; cycle 1: the Set timed out
        # but the Get shows it applied (its status was lost).
        self.assertEqual(summary["wrong_after_ack"], 1)
        self.assertEqual(summary["set_timeout_applied"], 1)
        self.assertEqual(summary["set_timeout_not_applied"], 0)
        self.assertEqual(summary["dut_after_start"], {"set_events": 1, "state_change": 1, "onoff_on": 0, "onoff_off": 1,
                                                       "sets_not_received": 1})

    def test_read_log_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.log"
            path.write_bytes(b"[    1.250] I (5) EXAMPLE: a\n[   12.000] b\n")
            self.assertEqual(pair.read_log(path), [(1.25, b"I (5) EXAMPLE: a"), (12.0, b"b")])




if __name__ == "__main__":
    unittest.main()
