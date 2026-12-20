# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Model fact tests for the libmesh chain harness (oracle/rv32/mesh_chain.py), required by review 41.

Every model has at least one tier-1 fact test, run on small fakes (no emulator, no retail text): each
expected value is a retail fact cited by function and offset (review 41, evidence/c3-snowball-08).
`NegativeControls` applies one mutation per fact to a copy of mesh_chain.py's source and requires that
fact's test to fail on it, so a wrong model cannot pass tier 1 untested.

Tier 2 (`RetailDerived`, needs ESP-IDF) re-derives facts from the pinned libnet80211.a with objdump at
run time: the classifier order and fields, and the vendor-IE OUIs.
"""
import os
import re
import shutil
import subprocess
import tempfile
import types
import unittest
from pathlib import Path

import syspath_guard

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "oracle/rv32/mesh_chain.py"
with syspath_guard.rv32_capacity():
    import mesh_chain

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave


# ---- fakes -----------------------------------------------------------------------------------------
class Mu:
    def __init__(self):
        self.mem, self.stopped = {}, False

    def mem_write(self, a, b):
        for i, x in enumerate(bytes(b)):
            self.mem[a + i] = x

    def mem_read(self, a, n):
        return bytes(self.mem.get(a + i, 0) for i in range(n))

    def emu_stop(self):
        self.stopped = True


class Img:
    symbols = {"g_mesh_topology": 0x9000, "g_mesh_init_ps_type": 0x9010, "WIFI_EVENT": 0x9020}

    def where(self, pc):
        return hex(pc)


class Fake:
    """A chain without the emulator: real Scheduler and Task, recorded task switches."""

    def __init__(self, mc):
        self.mc, self.switches, self.a0, self.regs = mc, [], None, [0] * 8
        self.mu, self.img = Mu(), Img()
        self.mu.mem_write(0x9020, (0x8000).to_bytes(4, "little"))
        self.scan = {"active": False, "aps": [], "sorted": None, "cursor": 0, "scannum": 0, "starts": 0,
                     "scan_id": 0, "config": mc.read_scan_config(self, 0)}
        self.wifi_state = {"inited": True, "started": True, "mode": 1}
        self.alloc_fail, self.fault, self.models = False, None, __import__("collections").Counter()
        self.evq, self.events, self.running, self.sems = [], [], None, {}
        self.handlers, self.heap, self.handles, self.queues, self.timers, self.groups = [], 0x40000, 0x100, {}, {}, {}
        self.sched = mc.Scheduler()
        self.app = mc.Task(0, "app", None, 0, 1, 0)
        self.wifi = mc.Task(1, "wifi", None, 0, mc.WIFI_TASK_PRIO, 0)
        self.event_task = mc.Task(2, "event", None, 0, mc.EVENT_TASK_PRIO, 0)
        self.event_task.pending = []
        for t in (self.app, self.wifi, self.event_task):
            self.sched.add(t)
            t.state, t.started = "blocked", True
        self.running = self.app
        self.app.state = "running"
        self._ra = lambda: 0

    def set_a0(self, v):
        self.a0 = v & 0xFFFFFFFF

    def reg(self, i):
        return self.regs[i]

    def alloc(self, n, internal=False):
        p = self.heap
        self.heap += (n + 15) & ~15
        return p

    def new_handle(self):
        self.handles += 1
        return self.handles

    def cstr(self, p, n=32):
        return bytes(self.mu.mem_read(p, n)).split(b"\0")[0].decode("latin1")

    def _yield_to(self, own_result):
        self.set_a0(own_result)
        self.sched.make_ready(self.running)
        self.switches.append(("yield", self.running.name, own_result))

    def _save_and_switch(self, t):
        self.switches.append(("switch", t.name))

    def __getattr__(self, name):           # the Chain methods under test, bound to the fake
        f = getattr(self.mc.Chain, name, None)
        if f is None or name.startswith("__"):
            raise AttributeError(name)
        return f.__get__(self)


def entry(rssi=-50, ie52=None, ie56=None, bssid=b"\x02\0\0\0\0\x01"):
    return {"bssid": bssid, "ssid": b"x", "primary": 6, "second": 0, "rssi": rssi & 0xFF, "authmode": 0,
            "ie52": ie52, "ie56": ie56}


def add(mc, c, rssi, bssid_last, frame_len=200):
    params = {84: 0, 104: 0, 88: 0, 92: 0, 96: 0, 100: 0, 36: 0, 108: 0}
    mc.scan_entry(c, 0x1000, frame_len, bytes([2, 0, 0, 0, 0, bssid_last]), b"s", params, rssi, 6)


# ---- one function per retail fact: True when the module `mc` models it -------------------------
def f_vnd_argmap(mc):
    # esp_wifi_vnd_mesh_init stores the low byte of a2 at msg+8; the handler passes snez(byte)
    f = mc.VND_MESH["esp_wifi_vnd_mesh_init"][1]
    return all(f([1, 2, a2])[2] == (1 if a2 & 0xFF else 0) for a2 in (0, 1, 0xFF, 0x100, 0x1234500))


def f_classifiers(mc):
    # ieee80211_parse_beacon +0x354..0x412 (re-derived from objdump at tier 2)
    return tuple(mc.CLASSIFIERS) == ((76, 84, 0), (84, 36, 7), (88, 88, 0), (92, 92, 0), (96, 96, 0),
                                     (100, 100, 0), (80, 104, 0), (104, 108, 0))


def f_prefilter(mc):
    # ieee80211_parse_beacon +0x252..0x33e, +0x33e/+0x368
    v = mc.vendor_prefilter
    ok = v(bytes([0x00, 0x50, 0xF2, 0x01, 1, 0]), False)                       # WPA
    ok &= v(bytes([0x00, 0x50, 0xF2, 0x02, 0, 1]), False)                      # WMM, ie[6] = 0, len 6
    ok &= not v(bytes([0x00, 0x50, 0xF2, 0x02, 5, 1]), False)                  # WMM OUI, ie[6] = 5: not taken
    ok &= not v(bytes([0x00, 0x50, 0xF2, 0x02, 2, 1]), False)                  # ie[6] = 2 (TSPEC): not taken
    ok &= not v(bytes([0x00, 0x50, 0xF2, 0x02, 0]), False)                     # len 5: WMM check skipped
    ok &= v(bytes([0x00, 0x50, 0xF2, 0x04, 1]), False)                         # WPS
    ok &= v(bytes([0x50, 0x6F, 0x9A, 0x1C, 1]), False)
    ok &= v(bytes([0x18, 0xFE, 0x34, 0x07, 1]), True) and not v(bytes([0x18, 0xFE, 0x34, 0x07, 1]), False)
    ok &= not v(bytes([0x11, 0x22, 0x33, 0x44, 1]), False)
    for oui in (bytes([0x50, 0x6F, 0x9A, 0x29]), bytes([0x50, 0x6F, 0x9A, 0x2B])):
        try:
            v(oui + b"\x01", False)
            ok = False
        except ValueError:
            pass
    return bool(ok)


def f_beacon_shape(mc):
    # sta_recv_mgmt +0x284 / +0x2b2 gates (rates, SSID, CSA, channel, DS, hidden), by construction (in a scan)
    c = Fake(mc)
    c.scan["active"] = True
    good = [(0, b"ssid"), (1, b"\x82\x84")]

    def rejects(ies, channel=6, cap=0x0001):
        try:
            mc.check_beacon_shape(c, ies, channel, cap)
            return False
        except ValueError:
            return True
    return (not rejects(good) and rejects([(0, b"ssid")]) and rejects([(0, b"s" * 33), (1, b"\x82")])
            and rejects([(0, b"ssid"), (1, bytes(16))]) and rejects([(0, b"ssid"), (1, bytes(10)), (50, bytes(6))])
            and not rejects([(0, b"ssid"), (1, bytes(10)), (50, bytes(5))])
            and rejects(good + [(37, b"\x01\x02\x03")]) and rejects(good + [(48, b"\x01")])
            and rejects(good + [(61, b"\x01")]) and rejects(good, cap=0x0011) and rejects(good + [(3, b"\x07")])
            and not rejects(good + [(3, b"\x06")]) and rejects(good, channel=14)
            and rejects([(0, b"\x00abc"), (1, b"\x82")])
            and rejects(good + [(68, b"\x01\x00")]))         # WAPI (review 42 S3): not generated


def f_ds_outside_scan(mc):
    # review 42 B2: outside a scan the RX channel is the home channel, which the harness does not track, so
    # neither a DS IE nor a chosen channel is generated; during a scan, the channel bitmap's bit n is channel n
    c = Fake(mc)
    good = [(0, b"ssid"), (1, b"\x82\x84")]

    def rejects(f):
        try:
            f()
            return False
        except ValueError:
            return True
    ok = rejects(lambda: mc.check_beacon_shape(c, good + [(3, b"\x06")], None, 1))
    ok &= rejects(lambda: mc.check_beacon_shape(c, good, 6, 1))
    ok &= rejects(lambda: mc.beacon(c, bytes(6), good, -50, channel=6))
    c.scan["active"] = True
    c.scan["config"] = dict(c.scan["config"], bitmap=1 << 6)
    ok &= not rejects(lambda: mc.check_beacon_shape(c, good + [(3, b"\x06")], 6, 1))
    ok &= rejects(lambda: mc.check_beacon_shape(c, good, 5, 1))
    return bool(ok)


def f_ssid_source(mc):
    # review 42 B1 / 44 B1': params+36 in walk order: the first SSID IE writes it (ieee80211_parse_beacon .L171
    # +0x1e2..0x1ee), and is_esp_mesh_ssid overwrites it with ie+7 (+0x3b0..0x3bc); the last writer wins.
    # parse_beacon drops only a length above 32 (.L206 +0x50a..0x512); a hidden SSID (length 0 or all zero
    # bytes, scan_check_hidden) is not generated
    w = mc.ssid_writer
    ok = w([(221, b"m"), (0, b"s"), (1, b"r")], {0}) == 1
    ok &= w([(0, b"s"), (221, b"m"), (1, b"r")], {1}) == 1
    ok &= w([(0, b"s"), (221, b"m")], set()) == 0
    ok &= w([(0, b"s"), (0, b"t"), (221, b"m"), (221, b"n")], {2, 3}) == 3
    ok &= w([(0, b"s"), (0, b"t")], set()) == 0
    ok &= [mc.ssid_dropped(n) for n in (0, 1, 32, 33)] == [False, False, False, True]
    ok &= [mc.ssid_hidden(b) for b in (b"", b"\0\0", b"a", b"\0a")] == [True, True, False, False]
    return bool(ok)


def f_override_ssid(mc):
    # review 44 B1' (N16): is_esp_mesh_ssid stores ie+7, which parse_beacon reads as an SSID element: its length
    # at ie+8 and its bytes from ie+9. An override whose length byte or bytes run past the IE is not generated
    mem = Mu()
    ie = 0x2000
    body = bytes([0x18, 0xFE, 0x34, 0x06, 0xAA, 0x00, 3]) + b"abc"  # ie+2..5 OUI, ie+6, ie+7 id, ie+8 len 3
    mem.mem_write(ie, bytes([221, len(body)]) + body)
    n, got = mc.override_ssid(mem.mem_read, ie, ie + 2 + len(body))
    ok = (n, got) == (3, b"abc")
    for end in (ie + 2 + len(body) - 1, ie + 8):                   # bytes, then the length byte, past the IE
        try:
            mc.override_ssid(mem.mem_read, ie, end)
            ok = False
        except ValueError:
            pass
    return bool(ok)


def f_scan_order(mc):
    # scan_add_ssid +0x16c..0x20e: by signed RSSI, strongest first, arrival order among equals
    c = Fake(mc)
    for rssi, last in ((-80, 1), (-40, 2), (-40, 3), (-90, 4), (10, 5), (-128, 6), (127, 7)):
        add(mc, c, rssi, last)
    return [e["bssid"][-1] for e in c.scan["aps"]] == [7, 5, 2, 3, 1, 4, 6]


def f_scan_filters(mc):
    # SCAN_MODEL: with an SSID or BSSID in libmesh's scan config only exact matches are generated
    c = Fake(mc)
    c.scan["config"] = dict(c.scan["config"], ssid=b"ab", bssid=bytes([2, 0, 0, 0, 0, 1]))
    params = {84: 0, 104: 0, 88: 0, 92: 0, 96: 0, 100: 0, 36: 0, 108: 0}

    def ok(ssid, bssid):
        try:
            mc.scan_entry(c, 0x1000, 200, bssid, ssid, params, -50, 6)
            return True
        except ValueError:
            return False
    return (not ok(b"abc", bytes([2, 0, 0, 0, 0, 1])) and not ok(b"a", bytes([2, 0, 0, 0, 0, 1]))
            and not ok(b"ab", bytes([2, 0, 0, 0, 0, 2])) and ok(b"ab", bytes([2, 0, 0, 0, 0, 1])))


def f_scan_window(mc):
    # the 62-byte +52 copy may not read past the frame
    c = Fake(mc)
    c.mu.mem_write(0x9010, (0).to_bytes(4, "little"))
    params = {84: 0x1000 + 39, 104: 0, 88: 0, 92: 0, 96: 0, 100: 0, 36: 0, 108: 0}
    try:
        mc.scan_entry(c, 0x1000, 100, bytes(6), b"s", params, -50, 6)
        return False
    except ValueError:
        return True


def f_scan_alloc_fail(mc):
    # allocation failure: no entry, scannum unchanged
    c = Fake(mc)
    c.alloc_fail = True
    add(mc, c, -50, 1)
    return c.scan["aps"] == [] and c.scan["scannum"] == 0


def f_scannum(mc):
    # scan_get_apnum: scannum; libmesh's pop (get_cur_ap_record) does not decrement it
    c = Fake(mc)
    add(mc, c, -50, 1)
    add(mc, c, -60, 2)
    mc.g_get_cur_ap_record(c, [16, 0, 0])
    mc.g_get_ap_num(c, [0x300])
    return c.mu.mem_read(0x300, 2) == (2).to_bytes(2, "little") and c.scan["scannum"] == 2


def f_get_ap_num_null(mc):
    # esp_wifi_scan_get_ap_num: 0x3001 (+0x10), then 0x3002 (+0x1c), then NULL -> 258 (+0x20..0x24)
    c = Fake(mc)
    ok = mc.g_get_ap_num(c, [0]) == 258
    c.wifi_state["started"] = False
    ok &= mc.g_get_ap_num(c, [0]) == 0x3002
    c.wifi_state["inited"] = False
    ok &= mc.g_get_ap_num(c, [0]) == 0x3001
    return bool(ok)


def f_get_ap_num_u16(mc):
    # *number is a uint16_t (esp_wifi.h): scannum 300 is written as two bytes
    c = Fake(mc)
    c.scan["scannum"] = 300
    c.mu.mem_write(0x300, b"\xEE\xEE\xEE")
    mc.g_get_ap_num(c, [0x300])
    return c.mu.mem_read(0x300, 3) == bytes([44, 1, 0xEE])


def f_cur_ap_info_sizes(mc):
    # get_cur_ap_info: *out = 0 first; -1 on an empty list; 1:58 16:62 8:13 9:58+13 24:62+13
    c = Fake(mc)
    c.mu.mem_write(0x300, b"\xAA" * 4)
    if mc.g_get_cur_ap_info(c, [1, 0x300]) != 0xFFFFFFFF or c.mu.mem_read(0x300, 4) != bytes(4):
        return False
    c.scan["aps"] = [entry(ie52=bytes(62), ie56=bytes(13))]
    want = {1: 58, 16: 62, 8: 13, 9: 71, 24: 75, 2: 0}
    for sel, n in want.items():
        mc.g_get_cur_ap_info(c, [sel, 0x300])
        if c.mu.mem_read(0x300, 4) != n.to_bytes(4, "little"):
            return False
    return True


def f_sort_record_returns_0(mc):
    # sort_get_cur_ap_record +0x15a..0x166: unlock, then li a0,0
    c = Fake(mc)
    c.scan["sorted"], c.scan["cursor"] = [entry(), entry()], 0
    return mc.g_sort_get_cur_ap_record(c, [16, 0x100, 0x200]) == 0


def f_sort_info_zero_out(mc):
    # sort_get_cur_ap_info +0x44: *out = 0 before both -1 paths
    c = Fake(mc)
    c.mu.mem_write(0x300, b"\x11\x22\x33\x44")
    return mc.g_sort_get_cur_ap_info(c, [1, 0x300]) == 0xFFFFFFFF and c.mu.mem_read(0x300, 4) == bytes(4)


def f_scan_start(mc):
    # a new scan clears the list and scannum but keeps the sorted state; scan_id 0, 1, .. wrapping at 128
    c = Fake(mc)
    c.scan["sorted"], c.scan["cursor"], c.scan["scannum"] = [entry()], 0, 3
    ids = []
    for _ in range(130):
        mc.g_scan_start(c, [0])
        ids.append(c.scan["scan_id"])
        c.scan["active"] = False                       # the scan ends before the next start
    return (c.scan["sorted"] is not None and c.scan["scannum"] == 0 and ids[:3] == [0, 1, 2]
            and ids[127] == 127 and ids[128] == 0)


def f_sort_ap_records(mc):
    # descending by key (+52[15], or LE16 +52[60..61] with g_mesh_topology), stable; scannum mismatch unmodelled
    c = Fake(mc)

    def ie(k15):
        b = bytearray(62)
        b[15] = k15
        return bytes(b)
    c.scan["aps"] = [entry(ie52=ie(3), bssid=b"\1" * 6), entry(ie52=ie(9), bssid=b"\2" * 6),
                     entry(ie52=None, bssid=b"\3" * 6), entry(ie52=ie(9), bssid=b"\4" * 6)]
    c.scan["scannum"] = 4
    mc.g_sort_ap_records(c, [])
    order = [e["bssid"][0] for e in c.scan["sorted"]]
    kept = c.scan["scannum"] == 4                      # sort_ap_records does not reset scannum
    c2 = Fake(mc)
    c2.scan["aps"], c2.scan["scannum"] = [entry()], 2
    mc.g_sort_ap_records(c2, [])
    return order == [2, 4, 1, 3] and kept and (c2.fault or "").startswith("unmodelled")


def f_dispatch_order(mc):
    # review 42 6.2: esp_event v6.1.1 dispatches in registration order: registration adds a new loop node
    # (878-907) or base node (289-292) whenever a later registration would otherwise run earlier, and
    # esp_event_loop_run (695-757) walks the nodes in list order
    any_id = 0xFFFFFFFF
    hs = [{"base": 5, "id": 1, "n": "id"}, {"base": 5, "id": any_id, "n": "any_id"},
          {"base": 0, "id": any_id, "n": "any_base"}, {"base": 6, "id": 1, "n": "other"},
          {"base": 5, "id": 2, "n": "id2"}]
    ok = [h["n"] for h in mc.dispatch_order(hs, 5, 1)] == ["id", "any_id", "any_base"]
    ok &= [h["n"] for h in mc.dispatch_order(hs, 6, 1)] == ["any_base", "other"]
    return bool(ok)


def f_register_dedup(mc):
    # registering the same (base, id, handler) again overwrites its argument and keeps its position
    c = Fake(mc)
    mc.g_event_register(c, [5, 2, 0x200, 0])
    mc.g_event_register(c, [5, 1, 0x100, 7])
    mc.g_event_register(c, [5, 1, 0x100, 8])
    return [(h["handler"], h["arg"]) for h in c.handlers] == [(0x200, 0), (0x100, 8)] and c.fault is None


def f_loop_guards(mc):
    # review 42 E4: register takes the loop mutex (876), which the loop holds for a whole dispatch
    # (695-777); unregister from a handler marks the node and posts a cleanup event (953-974). Not
    # modelled: either from another task mid-dispatch, or from inside a handler, ends the chain
    ok = True
    for fn, who in ((mc.g_event_register, "app"), (mc.g_event_unregister, "app"), (mc.g_event_unregister, "event"),
                    (mc.g_event_register, "event")):
        c = Fake(mc)
        c.event_task.pending = [(0x100, (0, 5, 1, 0))]
        c.running = c.app if who == "app" else c.event_task
        fn(c, [5, 1, 0x300, 0])
        ok &= (c.fault or "").startswith("unmodelled")
    c = Fake(mc)                                        # review 44 N9: the loop blocked inside a handler
    c.event_task.context = object()
    mc.g_event_register(c, [5, 1, 0x300, 0])
    ok &= (c.fault or "").startswith("unmodelled")
    c = Fake(mc)
    mc.g_event_register(c, [5, 1, 0x300, 0])            # no dispatch in progress: allowed
    ok &= c.fault is None and len(c.handlers) == 1
    return bool(ok)


def f_event_invalid_arg(mc):
    # review 44 latent: esp_event.c 862-866, an ANY_BASE registration with a specific id, and 1004-1006, a post
    # with ANY_BASE or ESP_EVENT_ANY_ID, return ESP_ERR_INVALID_ARG; a re-registration that is not the newest
    # registration is not modelled (retail de-duplicates per handler list, 186-195)
    c = Fake(mc)
    ok = mc.g_event_register(c, [0, 1, 0x300, 0]) == 0x102 and c.handlers == []
    mc.post_event(c, 0, 1, 0, 0, 0)
    ok &= c.a0 == 0x102 and c.evq == []
    mc.post_event(c, 5, 0xFFFFFFFF, 0, 0, 0)
    ok &= c.a0 == 0x102 and c.evq == []
    ok &= mc.g_event_register(c, [0, 0, 0x300, 0]) == 0x102                # review 48 M18: id 0 with ANY_BASE
    ok &= mc.g_event_register(c, [0, 0xFFFFFFFF, 0x310, 0]) == 0 and len(c.handlers) == 1   # M21: (ANY, ANY)
    c.evq = [(5, i, b"") for i in range(32)]
    mc.post_event(c, 0, 1, 0, 0, 0)
    ok &= c.a0 == 0x102                                 # M20: invalid on a full queue is still INVALID_ARG
    c.evq = []
    ok &= mc.g_event_unregister(c, [5, 1, 0x999, 0]) == 0x105              # not registered: NOT_FOUND (391-405)
    ok &= mc.g_event_unregister(c, [0, 1, 0x310, 0]) == 0x102              # ANY_BASE with an id (937-940)
    c.handlers = []
    mc.g_event_register(c, [5, 1, 0x300, 0])
    mc.g_event_register(c, [6, 1, 0x400, 0])
    mc.g_event_register(c, [5, 1, 0x300, 9])
    return bool(ok) and (c.fault or "").startswith("unmodelled")


def f_event_bound(mc):
    # a queue of 32: a 33rd post with timeout 0 returns ESP_ERR_TIMEOUT; with portMAX_DELAY the poster blocks
    c = Fake(mc)
    c.running, c.app.state, c.wifi.state = c.wifi, "blocked", "running"
    for i in range(32):
        mc.post_event(c, 5, i, 0, 0, 0)
    full = len(c.evq) == 32
    mc.post_event(c, 5, 99, 0, 0, 0)
    t = c.a0 == mc.ESP_ERR_TIMEOUT and len(c.evq) == 32
    mc.post_event(c, 5, 99, 0, 0, mc.PORT_MAX_DELAY)
    return full and t and c.wifi.state == "blocked" and c.wifi.waiting[0] == "evq"


def f_self_post(mc):
    # review 42 E1: esp_event_post_to (1071-1075) posts with timeout 0 from the loop's own task
    c = Fake(mc)
    c.evq = [(5, i, b"") for i in range(32)]
    c.running, c.app.state, c.event_task.state = c.event_task, "blocked", "running"
    mc.post_event(c, 5, 1, 0, 0, mc.PORT_MAX_DELAY)
    return c.a0 == mc.ESP_ERR_TIMEOUT and c.event_task.state != "blocked" and len(c.evq) == 32


def f_poster_wake(mc):
    # review 44 E2': taking an event readies the highest-priority poster blocked on the full queue (N6), but
    # its item enters the queue only when the poster runs and retries (FreeRTOS xQueueGenericSend), so a
    # handler's timeout-0 post can take the freed slot first; a poster that outranks the loop runs before
    # the loop's handler (N3)
    c = Fake(mc)
    c.evq = [(5, i, b"") for i in range(32)]
    c.app.state, c.app.waiting = "blocked", ("evq", None, (5, 98, b""))      # blocked first, priority 1
    c.wifi.state, c.wifi.waiting = "blocked", ("evq", None, (5, 99, b""))    # blocked later, priority 23
    c.running, c.event_task.state = None, "ready"
    mc.Chain._take_event(c, c.event_task)
    ok = len(c.evq) == 31 and c.wifi.state == "ready" and c.app.state == "blocked"
    ok &= mc.Chain._loop_yields(c, c.event_task)                             # wifi (23) before the handler
    ok &= mc.Chain._retry_post(c, c.wifi) and c.evq[-1] == (5, 99, b"") and c.wifi.wake_value == 0
    # a low-priority poster: the loop's handler runs first, and its timeout-0 post takes the freed slot
    c2 = Fake(mc)
    c2.evq = [(5, i, b"") for i in range(32)]
    c2.app.state, c2.app.waiting = "blocked", ("evq", None, (5, 98, b""))
    c2.running, c2.event_task.state = None, "ready"
    mc.Chain._take_event(c2, c2.event_task)
    ok &= not mc.Chain._loop_yields(c2, c2.event_task)
    c2.running, c2.event_task.state = c2.event_task, "running"
    mc.post_event(c2, 5, 7, 0, 0, mc.PORT_MAX_DELAY)                         # from a handler: timeout 0
    ok &= c2.a0 == 0 and c2.evq[-1] == (5, 7, b"")
    c2.running = None
    ok &= not mc.Chain._retry_post(c2, c2.app) and c2.app.state == "blocked" and c2.app.waiting[0] == "evq"
    ok &= c2.app.waiting[2] == (5, 98, b"") and c2.app.retry is None        # review 48 M2, M6
    # review 48 M3: a retried post into an empty queue readies the loop blocked waiting for a post
    c3 = Fake(mc)
    c3.app.retry, c3.event_task.state, c3.event_task.waiting = (5, 1, b""), "blocked", None
    ok &= mc.Chain._retry_post(c3, c3.app) and c3.event_task.state == "ready" and c3.app.retry is None
    return bool(ok)


def f_loop_yields_without_handlers(mc):
    # review 44 E2': with no handler for the taken event, the loop still yields to a poster it readied that
    # outranks it, before taking another event (FreeRTOS xQueueReceive yields to the higher-priority sender)
    c = Fake(mc)
    c.evq = [(5, i, b"") for i in range(32)]
    c.wifi.state, c.wifi.waiting = "blocked", ("evq", None, (5, 99, b""))
    c.running, c.event_task.state = None, "ready"
    return mc.Chain._next_handler(c, c.event_task) == "yield" and len(c.evq) == 31 and c.wifi.state == "ready"


def f_post_preempts_poster(mc):
    # review 44 N10: a post with room readies the loop task, which preempts a lower-priority poster
    c = Fake(mc)
    mc.post_event(c, 5, 1, 0, 0, 0)
    return c.switches == [("yield", "app", 0)] and len(c.evq) == 1


def f_model_post_preempts(mc):
    # review 42 E3: set_mode's events are posted by ppTask (priority 23), which then blocks, so the event
    # task (20) runs before a caller below 20 resumes: the caller yields after the model's posts
    c = Fake(mc)
    r = mc.g_set_mode(c, [3])                           # STA -> APSTA: AP_START
    ok = r is None and c.switches == [("yield", "app", 0)] and c.event_task.state == "ready"
    c2 = Fake(mc)
    r2 = mc.g_set_mode(c2, [1])                         # no change: no post, no yield
    c3 = Fake(mc)                                       # review 44 N11: a caller above the loop task
    c3.running, c3.app.state, c3.wifi.state = c3.wifi, "blocked", "running"
    r3 = mc.g_set_mode(c3, [3])
    return ok and r2 == 0 and c2.switches == [] and r3 == 0 and c3.switches == []


def f_set_mode_mixed(mc):
    # review 42 R14/R15: STA -> AP stops STA before starting AP; not started, only the mode is recorded
    c = Fake(mc)
    mc.g_set_mode(c, [2])
    ok = [e[1] for e in c.events if e[0] == "wifi_event"] == ["STA_STOP", "AP_START"]
    c2 = Fake(mc)
    c2.wifi_state["started"] = False
    ok &= mc.g_set_mode(c2, [2]) == 0 and not [e for e in c2.events if e[0] == "wifi_event"]
    ok &= c2.wifi_state["mode"] == 2 and c2.evq == []
    return bool(ok)


def f_mesh_send_event(mc):
    # review 42 E5: esp_mesh_send_event_internal (esp_wifi/src/mesh_event.c:22) = esp_event_post(MESH_EVENT,
    # id, data, size, 0): a queued post, ESP_ERR_TIMEOUT on a full queue
    c = Fake(mc)
    c.running, c.app.state, c.wifi.state = c.wifi, "blocked", "running"
    c.mu.mem_write(0x500, b"abcd")
    f = mc.MODELS["esp_mesh_send_event_internal"][1]
    f(c, [7, 0x500, 4])
    ok = len(c.evq) == 1 and c.evq[0][0] != 0 and c.evq[0][1:] == (7, b"abcd")
    c.evq = [(5, i, b"") for i in range(32)]
    f(c, [7, 0x500, 4])
    return bool(ok) and c.a0 == mc.ESP_ERR_TIMEOUT and c.wifi.state != "blocked"


def f_get_mode(mc):
    # esp_wifi_get_mode: 0x3001 (+0x10), NULL -> 258 (+0x16), else *mode = the stored mode (+0x28..0x2c)
    c = Fake(mc)
    f = mc.MODELS["esp_wifi_get_mode"][1]
    c.wifi_state["mode"] = 3
    c.mu.mem_write(0x300, b"\xEE" * 4)
    ok = f(c, [0x300]) == 0 and c.mu.mem_read(0x300, 4) == (3).to_bytes(4, "little")
    ok &= f(c, [0]) == 258
    c.wifi_state.update(started=False, mode=2)          # review 44 N12: not started is not an error here
    ok &= f(c, [0x300]) == 0 and c.mu.mem_read(0x300, 4) == (2).to_bytes(4, "little")
    c.wifi_state.update(inited=False, started=False, mode=0)
    ok &= f(c, [0]) == 0x3001
    return bool(ok)


def f_scan_stop(mc):
    # esp_wifi_scan_stop: 0x3001 (+0xc), 0x3002 (+0x18); its handler (wifi_scan_stop_process) is not modelled
    c = Fake(mc)
    f = mc.MODELS["esp_wifi_scan_stop"][1]
    c.wifi_state.update(inited=False, started=False, mode=0)
    ok = f(c, []) == 0x3001
    c.wifi_state.update(inited=True)
    ok &= f(c, []) == 0x3002
    c.wifi_state.update(started=True, mode=2)           # review 44 N13: the gate is started (g_ic+489), not STA
    f(c, [])
    return bool(ok) and (c.fault or "").startswith("unmodelled")


def f_ap_sta_unmodelled(mc):
    # review 42 2.3: aid, is_mesh_child and the station table come from association (P4); until then an AP
    # station event ends the chain as unmodelled and posts nothing
    c = Fake(mc)
    c.wifi_state["mode"] = 3
    r = mc.ap_sta_event(c, True, bytes(6), 1, False)
    return r == "fault" and (c.fault or "").startswith("unmodelled") and c.evq == []


def f_vnd_wake_guard(mc):
    # review 42 1.2: a nested handler that wakes another task, posts an event or creates a task ends the chain
    ok = True
    for act in ("wake", "post", "task"):
        c = Fake(mc)
        c.app.nested = [("esp_wifi_vnd_mesh_init", 0)]
        if act == "wake":
            c.wifi.state = "blocked"
            mc.Chain._wake(c, c.wifi, 1, 1)
        elif act == "post":
            mc.post_event(c, 5, 1, 0, 0, 0)
        else:
            c.regs = [0x1000, 0, 0, 0, 5, 0, 0, 0]
            mc.Chain._slot(c, "_task_create")
        ok &= (c.fault or "").startswith("unmodelled: the nested")
    return bool(ok)


def f_memory_guards(mc):
    # review 42 G1: page 0 (0..0xFFFF) is unmapped, so a NULL dereference faults; the g_ic vif pointers
    # (STA +16, AP +20) are guarded like g_wifi_nvs
    unmapped = all(base >= 0x10000 or base + size <= 0 for base, size in mc.MEMORY_MAPS)
    inside = lambda a: any(base <= a < base + size for base, size in mc.MEMORY_MAPS)
    return (unmapped and inside(mc.SENTINEL) and inside(mc.TRAMPOLINE) and mc.SENTINEL >= 0x10000
            and {(s, o) for s, o, _ in mc.VIF_POINTERS} == {("g_ic", 16), ("g_ic", 20)})


def f_scan_start_channel(mc):
    # review 44 S4 / review 48 C1: esp_wifi_scan_start takes a scan id (+0x42..0x74), then a non-zero channel that
    # fails ieee80211_regdomain_check_channel (1..14: the 2.4 GHz band bit and policy AUTO) returns 258 (+0x78..0xb0)
    c = Fake(mc)
    cfg = bytearray(44)
    cfg[8] = 15
    c.mu.mem_write(0x600, bytes(cfg))
    r = mc.g_scan_start(c, [0x600])
    ok = r == 258 and not c.scan["active"] and c.scan["starts"] == 1 and c.scan["scan_id"] == 0
    cfg[8] = 14                                         # review 48 C1: 1..14 under policy AUTO
    c.mu.mem_write(0x600, bytes(cfg))
    ok &= mc.g_scan_start(c, [0x600]) == 0 and c.scan["active"] and c.scan["scan_id"] == 1
    return bool(ok)


def f_chm_channels(mc):
    # review 48 C1: chm_check_channel_is_valid (wl_chm.o +0x0..0x20) accepts 1..14 with the 2.4 GHz band bit
    f = mc.MODELS["chm_check_channel_is_valid"][1]
    return [f(None, [ch]) for ch in (0, 1, 13, 14, 15)] == [0, 1, 1, 1, 0]


def f_alloc_fail_scope(mc):
    # review 48 S5: with alloc_fail, scan_start returns 257 after taking the id; a post with data returns
    # ESP_ERR_NO_MEM; the harness's own copies (taking an event's data) never fail
    c = Fake(mc)
    c.alloc_fail = True
    ok = mc.g_scan_start(c, [0]) == 257 and c.scan["starts"] == 1 and not c.scan["active"]
    c.running, c.app.state, c.wifi.state = c.wifi, "blocked", "running"
    c.mu.mem_write(0x500, b"abcd")
    mc.post_event(c, 5, 1, 0x500, 4, 0)
    ok &= c.a0 == mc.ESP_ERR_NO_MEM and c.evq == []
    mc.post_event(c, 5, 2, 0, 0, 0)                     # no data: nothing to copy
    ok &= c.a0 == 0 and len(c.evq) == 1
    c.heap = 0x800000
    c.alloc = lambda n, internal=False: mc.Chain.alloc(c, n, internal)
    ok &= c.alloc(8) == 0 and c.alloc(8, internal=True) != 0
    c.evq = [(5, 3, b"xy")]
    c.running, c.event_task.state = None, "ready"
    ok &= mc.Chain._take_event(c, c.event_task) is True
    return bool(ok)


def f_run_bounded(mc):
    # review 48 follow-up: a schedule that never settles (mutant M6 re-posted a retried item forever and hung
    # the Smoke run) ends with 'budget' after MAX_SWITCHES scheduler steps instead of looping
    t = types.SimpleNamespace(retry=(5, 1, b""), context=None)
    calls = []

    def retry(task):
        calls.append(1)
        if len(calls) > 5 * mc.MAX_SWITCHES:
            raise RuntimeError("unbounded")
        return False                                   # blocked again: the loop picks it again
    c = types.SimpleNamespace(sched=types.SimpleNamespace(pick=lambda: t), caller=None, app_returned=False,
                              event_task=None, _retry_post=retry)
    import sys
    stand_in = {"unicorn": types.SimpleNamespace(UcError=Exception),
                "unicorn.riscv_const": types.SimpleNamespace(UC_RISCV_REG_A0=0, UC_RISCV_REG_PC=0)}
    saved = {k: sys.modules.get(k) for k in stand_in}
    try:
        for k, v in stand_in.items():
            sys.modules.setdefault(k, v)                 # tier 1 has no unicorn; run() only imports names
        return mc.Chain.run(c) == "budget" and len(calls) == mc.MAX_SWITCHES
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)


def f_scan_start_guards(mc):
    # review 42 S2: a start while a scan is active is not modelled; S1: max_scan_ap_num (+41) != 0 evicts in
    # retail (scan_add_ssid +0x190..0x1d2) and is not modelled
    c = Fake(mc)
    c.scan["active"] = True
    mc.g_scan_start(c, [0])
    ok = (c.fault or "").startswith("unmodelled")
    c2 = Fake(mc)
    cfg = bytearray(44)
    cfg[41] = 4
    c2.mu.mem_write(0x600, bytes(cfg))
    mc.g_scan_start(c2, [0x600])
    return bool(ok) and (c2.fault or "").startswith("unmodelled")


def f_scan_done_data(mc):
    # scan_done +0x24a..0x266: {status, number = scannum, scan_id}
    c = Fake(mc)
    c.scan["scannum"], c.scan["scan_id"], c.scan["aps"] = 3, 5, [entry()]
    ok = mc.scan_done_data(c, 0) == bytes([0, 0, 0, 0, 3, 5])
    c.scan["scannum"] = 300                            # the u8 field takes the low byte
    return ok and mc.scan_done_data(c, 0)[4] == 44


def f_constants(mc):
    # ESP_SYSTEM_EVENT_QUEUE_SIZE 32; event task 20 (ESP_TASKD_EVENT_PRIO); Wi-Fi task 23 (pp_create_task)
    return (mc.EVENT_QUEUE_SIZE, mc.EVENT_TASK_PRIO, mc.WIFI_TASK_PRIO) == (32, 20, 23)


def f_getter_text(mc):
    # review 42 5.1: the citation recorded with every chain says what the code does
    return "pdTRUE" not in mc.GETTER_MODELS and "returns 0" in mc.GETTER_MODELS


def f_set_mode_order(mc):
    # wifi_set_mode_process: stops (STA, then AP) before starts (STA, then AP)
    c = Fake(mc)
    c.wifi_state["mode"] = 3
    mc.g_set_mode(c, [0])          # APSTA -> NULL: STA_STOP, AP_STOP
    c.wifi_state["mode"] = 0
    mc.g_set_mode(c, [3])          # NULL -> APSTA: STA_START, AP_START
    return [e[1] for e in c.events if e[0] == "wifi_event"] == ["STA_STOP", "AP_STOP", "STA_START", "AP_START"]


def f_vnd_guard(mc):
    # VND_MESH: a nested handler that blocks ends the chain as unmodelled
    c = Fake(mc)
    c.running.nested = [("esp_wifi_vnd_mesh_init", 0)]
    mc.Chain._block(c, ("recv", 1, 0), 0xFFFFFFFF)
    return (c.fault or "").startswith("unmodelled: the nested")


def expected_disconnect(ctx, st, frame, lo):
    """Review 44's hand derivation of ieee80211_sta_new_state with mesh on (ns.dis .L255/.L294 state 2, .L291
    state 3, +0x370 state 5, .L279.. assoc response; +0x45e next AP; +0x4c0 deferred; +0x16e pending)."""
    posts = ["stale"] if ctx["pending"] else []
    if ctx["root"] and ctx["next_ap"]:
        return {"posts": posts, "deferred": None, "next_ap": True}
    keep = 100 <= lo <= 111
    deferrable = st == 3 and lo in (0, 39)
    if st == 5:
        v = lo
    elif st == 2:
        v = {0: 3, 2: 2, 5: 5, 17: 5}.get(lo, lo if keep else 202)
    elif frame != "assoc_resp":
        v = (3 if lo == 0 else 39) if deferrable else (lo if lo in (4, 5) or keep else 202)
    else:
        v = 203 if deferrable else {17: 5, 53: 49, 208: 208}.get(lo, 203)
    if deferrable and not ctx["send"]:
        return {"posts": posts, "deferred": v, "next_ap": False}
    return {"posts": posts + [v], "deferred": None, "next_ap": False}


def f_disconnect_outcome(mc):
    # reason_sweep.py (mesh_disconnect_reasons.json) against the hand derivation, every row in every context
    # (review 44: full rows, not samples); the high byte never matters; the cases net80211 never passes raise
    r = mc.disconnect_outcome
    ctxs = [dict(root=a, next_ap=b, send=c, pending=d) for a in (0, 1) for b in (0, 1) for c in (0, 1) for d in (0, 1)]
    cases = [(st, f) for st in (2, 3, 5) for f in ("deauth", "disassoc")] + [(3, "assoc_resp")]
    for ctx in ctxs:
        for st, f in cases:
            for lo in range(256):
                if (f, lo) == ("assoc_resp", 0):
                    continue                              # status 0 is the success path
                if r(ctx, st, f, lo) != expected_disconnect(ctx, st, f, lo):
                    return False
            for code in (0x100 | 17, 0x7F27, 0x8027, 0xFF05, 0xFFFF):
                if r(ctx, st, f, code) != expected_disconnect(ctx, st, f, code & 0xFF):
                    return False
    ctx = ctxs[0]
    for kw in ({"mesh_on": False}, {"bss_node": False}):    # review 48: outside the swept state
        try:
            r(ctx, 5, "deauth", 1, **kw)
            return False
        except ValueError:
            pass
    for bad in ((5, "assoc_resp", 1), (4, "deauth", 1), (4, "disassoc", 1), (3, "assoc_resp", 0), (5, "deauth", 0x10000)):
        try:
            r(ctx, *bad)
            return False
        except ValueError:
            pass
    return True


FACTS = {name[2:]: fn for name, fn in globals().items() if name.startswith("f_")}

# (fact, source text to find, replacement): each must make exactly that fact fail
MUTANTS = [
    ("vnd_argmap", "1 if a[2] & 0xFF else 0", "1 if a[2] else 0"),
    ("classifiers", "((76, 84, 0), (84, 36, 7),", "((84, 36, 7), (76, 84, 0),"),
    ("prefilter", "if lr_mode and oui == OUI_ESP_T7:", "if oui == OUI_ESP_T7:"),
    ("beacon_shape", "not 1 <= len(rates[0]) <= 15", "not 1 <= len(rates[0]) <= 16"),
    ("scan_order", "aps.insert(pos, e)", "aps.append(e)"),
    ("scan_window", "params[84] + 62 > buf + flen", "params[84] + 61 > buf + flen"),
    ("scan_alloc_fail", "    if chain.alloc_fail:\n        return\n", ""),
    ("scannum", "(chain.scan[\"scannum\"] & 0xFFFF).to_bytes(2", "(len(chain.scan[\"aps\"]) & 0xFFFF).to_bytes(2"),
    ("get_ap_num_null", "    if not a[0]:\n        return 258                                  # +0x20..0x24\n", ""),
    ("cur_ap_info_sizes", "a = 58 if sel in (1, 9)", "a = 57 if sel in (1, 9)"),
    ("sort_record_returns_0", "return 0                                       # +0x15a..0x166: unlock, then li a0,0", "return 1"),
    ("sort_info_zero_out", "    chain.mu.mem_write(a[1], bytes(4))              # +0x44: *out = 0 before either -1 path\n", ""),
    ("scan_start", "sc.update(active=True, aps=[], scannum=0,", "sc.update(active=True, aps=[], sorted=None, scannum=0,"),
    ("sort_ap_records", "return e[\"ie52\"][15] if not topo", "return e[\"ie52\"][14] if not topo"),
    ("dispatch_order", "if h[\"base\"] == 0 or (base and", "if (base and"),
    ("scan_done_data", "chain.scan[\"scannum\"] & 0xFF, chain.scan[\"scan_id\"]", "len(chain.scan[\"aps\"]) & 0xFF, chain.scan[\"scan_id\"]"),
    ("constants", "EVENT_TASK_PRIO = 20", "EVENT_TASK_PRIO = 19"),
    ("set_mode_order", "for bit, name in ((1, \"STA_STOP\"), (2, \"AP_STOP\")):\n            if (old & bit)",
     "for bit, name in ((2, \"AP_STOP\"), (1, \"STA_STOP\")):\n            if (old & bit)"),
    ("disconnect_outcome", "    return _decode_outcome(row[code & 0xFF])", "    return _decode_outcome(row[code % 0xFF])"),
    ("ds_outside_scan", "    if not chain.scan[\"active\"] and channel is not None:\n        raise", "    if False:\n        raise"),
    ("ssid_source", "        elif k in overrides:\n            writer = k", "        elif k in overrides and writer is None:\n            writer = k"),
    ("get_ap_num_u16", "(chain.scan[\"scannum\"] & 0xFFFF).to_bytes(2", "(chain.scan[\"scannum\"] & 0xFF).to_bytes(2"),
    ("register_dedup", "            h[\"arg\"] = a[3]\n            return 0\n", "            pass\n"),
    ("loop_guards", "    return chain.running is ev or bool(ev.pending) or ev.context is not None", "    return False"),
    ("event_bound", "    if len(chain.evq) < EVENT_QUEUE_SIZE:\n        chain.evq.append(item)", "    if len(chain.evq) <= EVENT_QUEUE_SIZE:\n        chain.evq.append(item)"),
    ("self_post", "        timeout = 0                                # esp_event_post_to", "        pass                                       # esp_event_post_to"),
    ("poster_wake", "            poster.retry = poster.waiting[2]\n", "            self.evq.append(poster.waiting[2])\n            poster.retry = poster.waiting[2]\n"),
    ("loop_yields_without_handlers", "                if self._loop_yields(t):\n                    return \"yield\"", "                if False:\n                    return \"yield\""),
    ("chm_channels", "lambda h, a: 1 if 1 <= a[0] <= 14 else 0", "lambda h, a: 1 if 1 <= a[0] <= 13 else 0"),
    ("alloc_fail_scope", "    if data and size and chain.alloc_fail:\n        return chain.set_a0(ESP_ERR_NO_MEM)", "    if False:\n        return chain.set_a0(ESP_ERR_NO_MEM)"),
    ("run_bounded", "        for _ in range(MAX_SWITCHES):\n            t = self.sched.pick()", "        while True:\n            t = self.sched.pick()"),
    ("post_preempts_poster", "            if chain.sched.preempts(ev, chain.running):\n                return chain._yield_to(0)", "            if False:\n                return chain._yield_to(0)"),
    ("override_ssid", "    return n, bytes(read(ie + 9, n))", "    return n, bytes(read(ie + 8, n))"),
    ("event_invalid_arg", "        return ESP_ERR_INVALID_ARG                  # esp_event.c 862-866", "        pass                                        # esp_event.c 862-866"),
    ("scan_start_channel", "    if cfg[\"channel\"] and not 1 <= cfg[\"channel\"] <= 14:\n        return 258", "    if cfg[\"channel\"] and not 1 <= cfg[\"channel\"] <= 13:\n        return 258"),
    ("model_post_preempts", "    st[\"mode\"] = new\n    return _model_posted(chain, 0)", "    st[\"mode\"] = new\n    return 0"),
    ("set_mode_mixed", "    if st[\"started\"]:\n        if chain.scan[\"active\"]:", "    if True:\n        if chain.scan[\"active\"]:"),
    ("mesh_send_event", "    post_event(chain, base, a[0], a[1], a[2], 0)\n    return None", "    post_event(chain, base, a[0], a[1], a[2], PORT_MAX_DELAY)\n    return None"),
    ("get_mode", "    chain.mu.mem_write(a[0], chain.wifi_state[\"mode\"].to_bytes(4, \"little\"))", "    chain.mu.mem_write(a[0], chain.wifi_state[\"mode\"].to_bytes(1, \"little\"))"),
    ("scan_stop", "    chain.fault = \"unmodelled: esp_wifi_scan_stop (wifi_scan_stop_process)\"\n    chain.mu.emu_stop()\n    return None", "    chain.scan[\"active\"] = False\n    return 0"),
    ("ap_sta_unmodelled", "    chain.fault = \"unmodelled: AP station join/leave (association state, P4)\"\n    return \"fault\"", "    return \"app\""),
    ("vnd_wake_guard", "    if chain.running is not None and chain.running.nested:\n        chain.fault = f\"unmodelled: the nested {chain.running.nested[-1][0]} handler posted", "    if False:\n        chain.fault = f\"unmodelled: the nested {chain.running.nested[-1][0]} handler posted"),
    ("memory_guards", "MEMORY_MAPS = ((0x10000, 0x1000000 - 0x10000),)", "MEMORY_MAPS = ((0, 0x1000000),)"),
    ("scan_start_guards", "    if cfg[\"max_ap\"]:\n", "    if False:\n"),
    ("getter_text", "sort_get_cur_ap_record (advances; returns 0)", "sort_get_cur_ap_record (advances; returns pdTRUE)"),
    ("scan_filters", "if cfg[\"ssid\"] is not None and ssid != cfg[\"ssid\"]:", "if cfg[\"ssid\"] is not None and not ssid.startswith(cfg[\"ssid\"]):"),
    ("vnd_guard", "        if self.running is not None and self.running.nested:\n            self.fault = f\"unmodelled: the nested",
     "        if False:\n            self.fault = f\"unmodelled: the nested"),
]


def mutant_module(find, repl):
    text = SOURCE.read_text()
    assert text.count(find) == 1, f"mutation anchor not unique: {find!r}"
    mod = types.ModuleType("mesh_chain_mutant")
    mod.__file__ = str(SOURCE)
    exec(compile(text.replace(find, repl), str(SOURCE), "exec"), mod.__dict__)
    return mod


class Facts(unittest.TestCase):
    pass


for _name, _fn in FACTS.items():
    setattr(Facts, f"test_{_name}", (lambda fn: lambda self: self.assertTrue(fn(mesh_chain)))(_fn))


class NegativeControls(unittest.TestCase):
    def test_every_fact_has_a_mutant(self):
        self.assertEqual({m[0] for m in MUTANTS}, set(FACTS))

    def test_each_mutant_fails_its_fact(self):
        for fact, find, repl in MUTANTS:
            with self.subTest(fact=fact):
                mod = mutant_module(find, repl)
                try:
                    holds = FACTS[fact](mod)
                except Exception:          # a mutant that breaks the model outright is caught too
                    holds = False
                self.assertFalse(holds, f"mutant not caught: {fact}")


@unittest.skipUnless(os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-objdump"), "needs ESP-IDF (tier 2)")
class RetailDerived(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lib = Path(os.environ["IDF_PATH"], "components/esp_wifi/lib/esp32c3/libnet80211.a")
        cls.dis = {}
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["riscv32-esp-elf-ar", "x", str(lib), "ieee80211_input.o"], cwd=d, check=True)
            for fn in ("ieee80211_parse_beacon", "is_rsne_override_oui"):
                cls.dis[fn] = subprocess.run(["riscv32-esp-elf-objdump", "-d", "--no-show-raw-insn",
                                              f"--disassemble={fn}", str(Path(d, "ieee80211_input.o"))],
                                             capture_output=True, text=True, check=True).stdout

    def constants(self, text):
        """32-bit constants built by lui (+ addi) in TEXT."""
        out, pending = set(), {}
        for l in text.splitlines():
            m = re.search(r"\slui\s+(\w+),0x([0-9a-f]+)", l)
            if m:
                v = (int(m.group(2), 16) << 12) & 0xFFFFFFFF
                pending[m.group(1)] = v
                out.add(v)
                continue
            m = re.search(r"\saddi\s+(\w+),(\w+),(-?\d+)", l)
            if m and m.group(2) in pending:
                out.add((pending[m.group(2)] + int(m.group(3))) & 0xFFFFFFFF)
        return out

    def test_classifier_order_from_retail(self):
        lines = [l for l in self.dis["ieee80211_parse_beacon"].splitlines() if re.match(r"\s+[0-9a-f]+:\s", l)]
        start = next(k for k, l in enumerate(lines) if re.search(r"lw\s+a5,8\(s0\)", l))
        order, k = [], start + 1
        while k < len(lines):
            m = re.search(r"lw\s+a5,(\d+)\(s0\)", lines[k])
            if m:
                plus, field = 0, None
                for j in range(k + 1, min(k + 8, len(lines))):
                    a = re.search(r"addi\s+a5,s11,(\d+)", lines[j])
                    if a:
                        plus = int(a.group(1))
                    st = re.search(r"sw\s+(?:s11|a5),(\d+)\(s6\)", lines[j])
                    if st:
                        field = int(st.group(1))
                        break
                order.append((int(m.group(1)), field, plus))
            if re.search(r"lbu\s+a4,1\(s11\)", lines[k]) and order:
                break
            k += 1
        self.assertEqual(tuple(order), tuple(mesh_chain.CLASSIFIERS))

    def test_vendor_ouis_from_retail(self):
        word = lambda b: int.from_bytes(b, "little")
        pb = self.constants(self.dis["ieee80211_parse_beacon"])
        for oui in (mesh_chain.OUI_WPA, mesh_chain.OUI_WMM, mesh_chain.OUI_WPS, mesh_chain.OUI_1C,
                    mesh_chain.OUI_NVS_2B, mesh_chain.OUI_ESP_T7):
            self.assertIn(word(oui), pb, oui.hex())
        rs = self.constants(self.dis["is_rsne_override_oui"])      # compared as word + constant == 0
        self.assertIn((-word(mesh_chain.OUI_RSNE_OVERRIDE)) & 0xFFFFFFFF, rs)


if __name__ == "__main__":
    unittest.main()
