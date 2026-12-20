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


class Task:
    def __init__(self, name="t"):
        self.name, self.nested, self.state, self.waiting = name, [], "ready", None


class Fake:
    def __init__(self, mc):
        self.mu, self.img = Mu(), Img()
        self.mu.mem_write(0x9020, (0x8000).to_bytes(4, "little"))
        self.scan = {"active": False, "aps": [], "sorted": None, "cursor": 0, "scannum": 0, "starts": 0,
                     "scan_id": 0, "config": mc.read_scan_config(self, 0)}
        self.wifi_state = {"inited": True, "started": True, "mode": 1}
        self.alloc_fail, self.fault, self.models = False, None, __import__("collections").Counter()
        self.evq, self.events, self.running, self.sems = [], [], None, {}
        self.event_task = Task("event")
        self.event_task.state = "blocked"
        self._ra = lambda: 0

        class Sched:
            def make_ready(_, t):
                t.state = "ready"
        self.sched = Sched()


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
    # sta_recv_mgmt +0x284 / +0x2b2 gates (rates, SSID, CSA, channel, DS, hidden), by construction
    c = Fake(mc)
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
            and rejects([(0, b"\x00abc"), (1, b"\x82")]))


def f_scan_order(mc):
    # scan_add_ssid +0x16c..0x20e: by signed RSSI, strongest first, arrival order among equals
    c = Fake(mc)
    for rssi, last in ((-80, 1), (-40, 2), (-40, 3), (-90, 4)):
        add(mc, c, rssi, last)
    return [e["bssid"][-1] for e in c.scan["aps"]] == [2, 3, 1, 4]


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
    return mc.g_get_ap_num(Fake(mc), [0]) == 258                          # +0x20..0x24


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
    c2 = Fake(mc)
    c2.scan["aps"], c2.scan["scannum"] = [entry()], 2
    mc.g_sort_ap_records(c2, [])
    return order == [2, 4, 1, 3] and (c2.fault or "").startswith("unmodelled")


def f_dispatch_order(mc):
    # esp_event.c loop dispatch: ANY_BASE, then the base's ANY_ID, then the id's own
    hs = [{"base": 5, "id": 1, "n": "id"}, {"base": 5, "id": 0xFFFFFFFF, "n": "any_id"},
          {"base": 0, "id": 0xFFFFFFFF, "n": "any_base"}, {"base": 6, "id": 1, "n": "other"}]
    return [h["n"] for h in mc.dispatch_order(hs, 5, 1)] == ["any_base", "any_id", "id"]


def f_scan_done_data(mc):
    # scan_done +0x24a..0x266: {status, number = scannum, scan_id}
    c = Fake(mc)
    c.scan["scannum"], c.scan["scan_id"], c.scan["aps"] = 3, 5, [entry()]
    return mc.scan_done_data(c, 0) == bytes([0, 0, 0, 0, 3, 5])


def f_constants(mc):
    # ESP_SYSTEM_EVENT_QUEUE_SIZE 32; event task 20 (ESP_TASKD_EVENT_PRIO); Wi-Fi task 23 (pp_create_task)
    return (mc.EVENT_QUEUE_SIZE, mc.EVENT_TASK_PRIO, mc.WIFI_TASK_PRIO) == (32, 20, 23)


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
    c.running = Task("app")
    c.running.nested = [("esp_wifi_vnd_mesh_init", 0)]
    mc.Chain._block(c, ("recv", 1, 0), 0xFFFFFFFF)
    return (c.fault or "").startswith("unmodelled: the nested")


def f_disconnect_reason(mc):
    # reason_sweep.py over ieee80211_sta_new_state (mesh_disconnect_reasons.json): connected, the low byte;
    # authenticating, 3/2/5 else 202; associating, no event for 0 and 39, 4/5 else 203; a failed association
    # response, 17 -> 5, 53 -> 49, 208, no event for 0 and 39, else 203; only the low byte matters
    r = mc.disconnect_reason
    ok = all(r(5, f, c) == c & 0xFF for f in ("deauth", "disassoc") for c in (0, 1, 3, 0x100, 0x1FF, 0xFFFF))
    ok &= [r(2, "deauth", c) for c in (0, 1, 2, 5, 6, 0x105)] == [3, 202, 2, 5, 202, 5]
    ok &= [r(3, "disassoc", c) for c in (0, 39, 4, 5, 1, 0x227)] == [None, None, 4, 5, 203, None]
    ok &= [r(3, "assoc_resp", c) for c in (17, 53, 208, 39, 0x100, 1)] == [5, 49, 208, None, None, 203]
    for bad in ((5, "assoc_resp", 1), (4, "deauth", 1), (3, "assoc_resp", 0), (5, "deauth", 0x10000)):
        try:
            r(*bad)
            ok = False
        except ValueError:
            pass
    return bool(ok)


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
    ("dispatch_order", "return ([h for h in handlers if h[\"base\"] == 0] +", "return ([] +"),
    ("scan_done_data", "chain.scan[\"scannum\"] & 0xFF, chain.scan[\"scan_id\"]", "len(chain.scan[\"aps\"]) & 0xFF, chain.scan[\"scan_id\"]"),
    ("constants", "EVENT_TASK_PRIO = 20", "EVENT_TASK_PRIO = 19"),
    ("set_mode_order", "for bit, name in ((1, \"STA_STOP\"), (2, \"AP_STOP\")):\n            if (old & bit)",
     "for bit, name in ((2, \"AP_STOP\"), (1, \"STA_STOP\")):\n            if (old & bit)"),
    ("disconnect_reason", "    return _REASONS[str(old_state)][frame][code & 0xFF]", "    return _REASONS[str(old_state)][frame][code % 0xFF]"),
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
