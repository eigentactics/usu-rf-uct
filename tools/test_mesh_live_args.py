# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""oracle/rv32/mesh_live_args.py: the live-argument and return-use tables (review 47 R-B follow-up).

Tier 1: facts about the parser, the variadic test and the return-use rule, each with a negative-control
mutant, and properties of the committed tables. Tier 2 (C3_CHECK_TIER=2): the tables regenerate
byte-identical from the pinned archives.
"""
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "oracle/rv32/mesh_live_args.py"
TIER2 = os.environ.get("C3_CHECK_TIER") == "2"


def load(text=None):
    mod = types.ModuleType("mesh_live_args_under_test")
    mod.__file__ = str(SOURCE)
    exec(compile(text or SOURCE.read_text(), str(SOURCE), "exec"), mod.__dict__)
    return mod


def f_numbered_section(m):
    # pm_is_waked lives in .wifislprxiram.2: its label names it, not the section
    dump = ("Disassembly of section .wifislprxiram.2:\n\n00000000 <pm_is_waked>:\n"
            "   0:\t4501                \tc.li\ta0,0\n   2:\t8082                \tc.jr\tra\n")
    funcs = m.parse(dump)
    return len(funcs.get("pm_is_waked", [])) == 2 and not funcs.get("2")


def ins(mn, ops):
    return {"mn": mn, "ops": ops}


def f_abi_variadic(m):
    # wifi_log: a5..a7 at frame-12/-8/-4 (the va_list save area); esp_wifi_set_sta_key_internal (9 named
    # parameters) spills a5..a7 lower in its frame and keeps ra at the top
    variadic = [ins("c.addi16sp", "sp,-80"), ins("c.swsp", "a5,68(sp)"), ins("c.swsp", "a6,72(sp)"),
                ins("c.swsp", "a7,76(sp)"), ins("c.swsp", "ra,60(sp)")]
    fixed = [ins("c.addi16sp", "sp,-48"), ins("c.swsp", "a5,20(sp)"), ins("c.swsp", "a6,16(sp)"),
             ins("c.swsp", "a7,12(sp)"), ins("c.swsp", "ra,44(sp)")]
    return m.abi_variadic(variadic) and not m.abi_variadic(fixed)


def f_ret_unused(m):
    # X: called, a0 dead after the call -> unused. Y: a0 read after the call -> used. Z: tail-called from a
    # function whose own result is read -> used. W: address taken -> not listed. V: named in ESP-IDF -> not listed
    def call(callee, tail=False):
        return (set(), {"a0", "ra"}, [] if tail else [1], callee, True)
    use_a0 = (({"a0"}), set(), [2], None, False)
    ret = (set(), set(), [], None, False)
    graphs = {
        "caller_x": [call("X"), ret],
        "caller_y": [call("Y"), use_a0, ret],
        "T": [call("Z", tail=True)],
        "caller_t": [call("T"), use_a0, ret],
        "caller_w": [call("W"), ret],
        "caller_v": [call("V"), ret],
        "X": [ret], "Y": [ret], "Z": [ret], "W": [ret], "V": [ret],
    }
    unused = m.ret_unused(graphs, {}, {"W"}, {"V"})
    return "X" in unused and not {"Y", "Z", "T", "W", "V"} & set(unused)


FACTS = {n[2:]: f for n, f in globals().items() if n.startswith("f_")}
MUTANTS = [
    ("numbered_section", "        m = LABEL.match(line)\n        if m:\n            current = funcs.setdefault(m.group(1), [])",
     "        m = None\n        if m:\n            current = funcs.setdefault(m.group(1), [])"),
    ("abi_variadic", '    return saved.get("a7") == frame - 4 and saved.get("a6") == frame - 8 and saved.get("a5") == frame - 12',
     '    return {"a5", "a6", "a7"} <= set(saved)'),
    ("ret_unused", '            if "a0" in set().union(*(live[k] for k in succ)):',
     '            if False:'),
]


class Facts(unittest.TestCase):
    pass


for _n, _f in FACTS.items():
    setattr(Facts, f"test_{_n}", (lambda f: lambda self: self.assertTrue(f(load())))(_f))


class NegativeControls(unittest.TestCase):
    def test_every_fact_has_a_mutant(self):
        self.assertEqual({m[0] for m in MUTANTS}, set(FACTS))

    def test_each_mutant_fails_its_fact(self):
        text = SOURCE.read_text()
        for fact, find, repl in MUTANTS:
            with self.subTest(fact=fact):
                self.assertEqual(text.count(find), 1, "mutation anchor not unique")
                try:
                    holds = FACTS[fact](load(text.replace(find, repl)))
                except Exception:
                    holds = False
                self.assertFalse(holds, f"mutant not caught: {fact}")


class CommittedTables(unittest.TestCase):
    live = json.loads((ROOT / "oracle/rv32/mesh_live_args.json").read_text())
    unused = json.loads((ROOT / "oracle/rv32/mesh_ret_unused.json").read_text())

    def test_no_section_numbers_as_names(self):
        self.assertEqual([k for k in self.live if k.isdigit()], [])

    def test_named_callees(self):
        for name, regs in (("pm_is_waked", []), ("mesh_get_vnd_roots_len", []), ("esp_wifi_connect", []),
                           ("esp_wifi_disconnect", []), ("esp_mesh_send_event_internal", [0, 1, 2]),
                           ("crc32_le", [0, 1, 2])):
            self.assertEqual(self.live.get(name), regs, name)
        self.assertNotIn("wifi_log", self.live)                       # variadic
        self.assertIn("esp_wifi_set_sta_key_internal", self.live)     # 9 named parameters: not variadic

    def test_ret_unused(self):
        # review 47's example: mesh_nwk_process_nvs_settings discards esp_mesh_ap_list_clear's result
        self.assertIn("esp_mesh_ap_list_clear", self.unused)
        self.assertEqual(self.unused, sorted(set(self.unused)))


@unittest.skipUnless(TIER2, "tier 2: regenerates the tables from the pinned archives (ESP-IDF)")
class Reproducible(unittest.TestCase):
    def test_tables_regenerate_identically(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, "-B", str(SOURCE), "--out", d], capture_output=True, text=True,
                               timeout=1800, cwd=ROOT)
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            for name in ("mesh_live_args.json", "mesh_ret_unused.json"):
                self.assertEqual(Path(d, name).read_text(), (ROOT / "oracle/rv32" / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
