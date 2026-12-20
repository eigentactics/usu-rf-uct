# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewers' mutants of oracle/rv32/mesh_chain.py: the libmesh chain harness's mutation suite.

Each independent review of the harness models writes mutants: small wrong versions of a model. They
are kept here, re-anchored to the current code, and tools/test_mesh_chain_mutants.py requires the
harness's tests to kill every one (coordinator ruling after review 42). A model edit that moves an
anchor fails tier 1 (TestAnchors) until the mutant is re-anchored, so no mutant can quietly drop out.
Later reviews add theirs. Entries: (id, review, target, find, replace). `find` must occur exactly once.
"""
ANCHOR_R = "    return _decode_outcome(row[code & 0xFF])"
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
    ("R1", 42, "the SSID length drop gate off by one (re-anchored after review 44 B1')", "    return n > 32", "    return n >= 32"),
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
    ("R9", 42, "scan id wraps at 256", 'sc["scan_id"] = sc["starts"] % 128', 'sc["scan_id"] = sc["starts"] & 0xFF'),
    ("R10", 42, "a duplicate registration appends", '            h["arg"] = a[3]\n            return 0\n', "            pass\n"),
    ("R11", 42, "ANY_BASE handlers first (review 41's prescription; wrong)",
     "    any_id = 0xFFFFFFFF\n    return [h for h in handlers\n",
     '    any_id = 0xFFFFFFFF\n    handlers = sorted(handlers, key=lambda h: h["base"] != 0)\n    return [h for h in handlers\n'),
    ("R12", 42, "the queue holds 33", "    if len(chain.evq) < EVENT_QUEUE_SIZE:\n        chain.evq.append(item)",
     "    if len(chain.evq) <= EVENT_QUEUE_SIZE:\n        chain.evq.append(item)"),
    ("R13", 42, "a woken poster's item is lost (re-anchored after review 44 E2')",
     "            poster.retry = poster.waiting[2]\n", "            poster.retry = None\n"),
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
    # review 44 (infeasible-review-44/REVIEW.md section 3), re-anchored after its fixes
    ("N1", 44, "self-post timeout 0 also for the Wi-Fi task", "    if chain.running is chain.event_task:\n        timeout = 0",
     "    if chain.running in (chain.event_task, chain.wifi):\n        timeout = 0"),
    ("N2", 44, "a timeout-0 post to a full queue returns ESP_OK", "    if timeout == 0:\n        return chain.set_a0(ESP_ERR_TIMEOUT)",
     "    if timeout == 0:\n        return chain.set_a0(0)"),
    ("N3", 44, "the loop runs its handler before a woken poster that outranks it",
     "        return self.sched.pick() is not t", "        return False"),
    ("N4", 44, "the woken poster's item goes to the front", "            self.evq.append(item)", "            self.evq.insert(0, item)"),
    ("N5", 44, "the woken poster's post returns ESP_ERR_TIMEOUT", "            t.wake_value = 0\n", "            t.wake_value = 0x107\n"),
    ("N6", 44, "waiters woken FIFO, ignoring priority",
     "        return min(ws, key=lambda t: (-t.prio, t.ready_since)) if ws else None",
     "        return min(ws, key=lambda t: t.ready_since) if ws else None"),
    ("N7", 44, "a base's ANY_ID handlers before its id handlers",
     '    return [h for h in handlers\n            if h["base"] == 0 or (base and h["base"] == base and (h["id"] == any_id or h["id"] == eid))]',
     '    return sorted([h for h in handlers\n            if h["base"] == 0 or (base and h["base"] == base and (h["id"] == any_id or h["id"] == eid))],'
     ' key=lambda h: (h["base"] == 0, h["id"] != any_id))'),
    ("N8", 44, "a duplicate registration moves to the end", '            h["arg"] = a[3]\n            return 0\n',
     '            chain.handlers.remove(h)\n            break\n'),
    ("N9", 44, "the registration guard ignores a loop blocked inside a handler",
     "    return chain.running is ev or bool(ev.pending) or ev.context is not None",
     "    return chain.running is ev or bool(ev.pending)"),
    ("N10", 44, "a post with room does not preempt a lower-priority poster",
     "            if chain.sched.preempts(ev, chain.running):\n                return chain._yield_to(0)",
     "            if False:\n                return chain._yield_to(0)"),
    ("N11", 44, "_model_posted yields even when the caller outranks the loop",
     '    if ev.state == "ready" and chain.sched.preempts(ev, chain.running):', '    if ev.state == "ready":'),
    ("N12", 44, "get_mode returns 0x3002 when not started",
     '    if not a[0]:\n        return 258\n    chain.mu.mem_write(a[0], chain.wifi_state["mode"]',
     '    if not chain.wifi_state["started"]:\n        return 0x3002\n    if not a[0]:\n        return 258\n'
     '    chain.mu.mem_write(a[0], chain.wifi_state["mode"]'),
    ("N13", 44, "scan_stop gates on the STA bit, not started",
     '    err = _wifi_err(chain)\n    if err:\n        return err\n    chain.fault = "unmodelled: esp_wifi_scan_stop',
     '    if not chain.wifi_state["inited"]:\n        return 0x3001\n    if not chain.wifi_state["mode"] & 1:\n'
     '        return 0x3002\n    chain.fault = "unmodelled: esp_wifi_scan_stop'),
    ("N14", 44, "the guard windows are mapped", "MEMORY_MAPS = ((0x10000, 0x1000000 - 0x10000),)",
     "MEMORY_MAPS = ((0x10000, 0x1000000 - 0x10000), (0x30000000, 0x100000))"),
    ("N15", 44, "page 0 unmapped only up to 0x1000", "MEMORY_MAPS = ((0x10000, 0x1000000 - 0x10000),)",
     "MEMORY_MAPS = ((0x1000, 0x1000000 - 0x1000),)"),
    ("N16", 44, "the override SSID read one byte early", "    return n, bytes(read(ie + 9, n))", "    return n, bytes(read(ie + 8, n))"),
    ("N17", 44, "an override before the SSID IE still wins", "        elif k in overrides:\n            writer = k",
     "        elif k in overrides:\n            writer, seen_ssid = k, True"),
    ("N18", 44, "state-3 deauth/disassoc 208 posts no event", ANCHOR_R,
     '    if old_state == 3 and frame != "assoc_resp" and code & 0xFF == 208:\n'
     '        return {"posts": [], "deferred": None, "next_ap": False}\n' + ANCHOR_R),
    ("N19", 44, "disassoc accepted in state 4", '"disassoc": (2, 3, 5)', '"disassoc": (2, 3, 4, 5)'),
    ("N20", 44, "the low-byte rule broken above 0x7FFF", ANCHOR_R,
     "    return _decode_outcome(row[(code if code < 0x8000 else 0) & 0xFF])"),
]
# Retail-correct controls (review 44 N21, N22): the tests must accept them (a control that is killed means a
# test rejects retail behaviour). Same shape as MUTANTS.
CONTROLS = [
    ("N21", 44, "state 2, code 17 -> 5 (retail with mesh on)", ANCHOR_R,
     '    if old_state == 2 and code & 0xFF == 17 and not (context["root"] and context["next_ap"]):\n'
     '        return {"posts": (["stale"] if context["pending"] else []) + [5], "deferred": None, "next_ap": False}\n'
     + ANCHOR_R),
    ("N22", 44, "state-3 codes 0 and 39 post 3 and 39 when the send succeeds (retail)", ANCHOR_R,
     '    if (old_state == 3 and frame != "assoc_resp" and code & 0xFF in (0, 39) and context["send"]\n'
     '            and not (context["root"] and context["next_ap"])):\n'
     '        return {"posts": (["stale"] if context["pending"] else []) + [3 if code & 0xFF == 0 else 39],'
     ' "deferred": None, "next_ap": False}\n' + ANCHOR_R),
]
