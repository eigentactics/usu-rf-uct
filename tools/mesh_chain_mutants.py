# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewers' mutants of oracle/rv32/mesh_chain.py: the libmesh chain harness's mutation suite.

Each independent review of the harness models writes mutants: small wrong versions of a model. They
are kept here, re-anchored to the current code, and tools/test_mesh_chain_mutants.py requires the
harness's tests to kill every one (coordinator ruling after review 42). A model edit that moves an
anchor fails tier 1 (TestAnchors) until the mutant is re-anchored, so no mutant can quietly drop out.
Later reviews add theirs. Entries: (id, review, target, find, replace). `find` must occur exactly once.
"""
MUTANTS = [
    # review 41 (infeasible-review-41/REVIEW.md, "mutants")
    ("41-1", 41, "classifier order", "((76, 84, 0), (84, 36, 7),", "((84, 36, 7), (76, 84, 0),"),
    ("41-2", 41, "get_cur_ap_info size", "a = 58 if sel in (1, 9)", "a = 57 if sel in (1, 9)"),
    ("41-3", 41, "type-7 skip removed", "        if lr_mode and oui == OUI_ESP_T7:\n            return True",
     "        if False:\n            return True"),
    ("41-4", 41, "event task priority", "EVENT_TASK_PRIO = 20", "EVENT_TASK_PRIO = 19"),
    ("41-5", 41, "VND a2 byte", "1 if a[2] & 0xFF else 0", "1 if a[2] else 0"),
    ("41-6", 41, "+52 window", "params[84] + 62 > buf + flen", "params[84] + 62 > buf + flen + 1"),
    # review 42 (infeasible-review-42/REVIEW.md section 4), re-anchored after its fixes
    ("R1", 42, "mesh-SSID override of length 0 accepted", "    return 1 <= n <= 32", "    return 0 <= n <= 32"),
    ("R2", 42, "channel bitmap off by one", 'not (cfg["bitmap"] >> channel) & 1', 'not (cfg["bitmap"] >> (channel - 1)) & 1'),
    ("R3", 42, "WMM taken for ie[6] = 2", "body[4] in (0, 1)", "body[4] in (0, 1, 2)"),
    ("R4", 42, "WMM length gate len > 4", "if n > 5 and oui == OUI_WMM", "if n > 4 and oui == OUI_WMM"),
    ("R5", 42, "scan list by the unsigned RSSI", 'signed(x["rssi"]) < signed(e["rssi"])', 'x["rssi"] < e["rssi"]'),
    ("R6", 42, "sort resets scannum", "chain.scan.update(aps=[], sorted=arr, cursor=0)",
     "chain.scan.update(aps=[], sorted=arr, cursor=0, scannum=0)"),
    ("R7", 42, "get_ap_num writes a u8", '(chain.scan["scannum"] & 0xFFFF).to_bytes(2, "little")',
     '(chain.scan["scannum"] & 0xFF).to_bytes(1, "little")'),
    ("R8", 42, "get_ap_num(NULL) returns ESP_OK", "        return 258                                  # +0x20..0x24",
     "        return 0                                    # +0x20..0x24"),
    ("R9", 42, "scan id wraps at 256", 'scan_id=sc["starts"] % 128', 'scan_id=sc["starts"] & 0xFF'),
    ("R10", 42, "a duplicate registration appends", '            h["arg"] = a[3]\n            return 0\n', "            pass\n"),
    ("R11", 42, "ANY_BASE handlers first (review 41's prescription; wrong)",
     "    any_id = 0xFFFFFFFF\n    return [h for h in handlers\n",
     '    any_id = 0xFFFFFFFF\n    handlers = sorted(handlers, key=lambda h: h["base"] != 0)\n    return [h for h in handlers\n'),
    ("R12", 42, "the queue holds 33", "    if len(chain.evq) < EVENT_QUEUE_SIZE:\n        chain.evq.append(item)",
     "    if len(chain.evq) <= EVENT_QUEUE_SIZE:\n        chain.evq.append(item)"),
    ("R13", 42, "a woken poster's item is lost", "            self.evq.append(poster.waiting[2])\n            poster.wake_value = 0",
     "            poster.wake_value = 0"),
    ("R14", 42, "starts before stops",
     'for bit, name in ((1, "STA_STOP"), (2, "AP_STOP")):\n            if (old & bit) and not (new & bit):\n'
     '                _post_wifi_event(chain, name)\n        for bit, name in ((1, "STA_START"), (2, "AP_START")):\n'
     '            if (new & bit) and not (old & bit):\n                _post_wifi_event(chain, name)',
     'for bit, name in ((1, "STA_START"), (2, "AP_START")):\n            if (new & bit) and not (old & bit):\n'
     '                _post_wifi_event(chain, name)\n        for bit, name in ((1, "STA_STOP"), (2, "AP_STOP")):\n'
     '            if (old & bit) and not (new & bit):\n                _post_wifi_event(chain, name)'),
    ("R15", 42, "events posted while Wi-Fi is not started", '    if st["started"]:\n        if chain.scan["active"]:',
     '    if True:\n        if chain.scan["active"]:'),
    ("R16", 42, "the VND wake guard removed",
     "        if self.running is not None and self.running.nested and task is not self.running:", "        if False:"),
    ("R17", 42, "SSID filter by prefix", 'if cfg["ssid"] is not None and ssid != cfg["ssid"]:',
     'if cfg["ssid"] is not None and not ssid.startswith(cfg["ssid"]):'),
    ("R18", 42, "scan_done number saturates", 'struct.pack("<IBB", status, chain.scan["scannum"] & 0xFF',
     'struct.pack("<IBB", status, min(chain.scan["scannum"], 255)'),
]
