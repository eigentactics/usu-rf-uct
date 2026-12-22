# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy domain screen (ii), arguments (tools/phy_caller_args.py, targets._phy_stub_domain).

- Census (stdlib): a mutated caller passing a new constant widens the body's set; values paths set
  together stay together (no cross product); a caller's incoming argument passed through takes the
  caller's own callers' values, and is unknown when the caller is unconstrained; a call or an address
  reached through a section symbol plus an addend is attributed to the function it lands in, also when
  the symbol is defined in another member (review 73 M3); a site
  in a CONFIG_ESP_PHY_ENABLE_CERT_TEST archive never widens a set.
- Table (stdlib): oracle/rv32/phy_caller_args.json's screen rows follow from its sites and live sets.
- Screen (unicorn, under uv when not importable here): a case outside the set is labelled, naming the
  registers, and gets in-domain twins (one per tuple); an in-domain case is not labelled; a register
  the case leaves to the fixture fill is labelled (fail closed); an "addr" register's twin is a caller
  frame slot; and
  the control: with the body's row removed the out-of-set case goes through unlabelled.
- Regeneration (ESP-IDF): the tracked table equals what the tool writes from the pinned archives.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import syspath_guard

with syspath_guard.rv32_capacity():
    import retail_arity as ra
    import phy_caller_args as pca
    import domain_label
    import targets
    try:  # the callback modules import unicorn; without it, UnderUv reruns Screen with it
        import wave43_callbacks  # noqa: F401
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "oracle/rv32/phy_caller_args.json"
ARENA = 0x400000


def fn(name, body, archive="libnet80211.a"):
    """A ra.Function from objdump -dr style lines (offset: op operands; '@SYM' adds a CALL reloc)."""
    lines = [f"00000000 <{name}>:"]
    for off, text in body:
        ins, _, reloc = text.partition("@")
        lines.append(f"  {off:x}:\t00000000          \t{ins}")
        if reloc:
            lines.append(f"\t\t\t{off:x}: R_RISCV_CALL\t{reloc}")
    (f,) = ra.parse("\n".join(lines), "t.o")
    f.jump_tables, f.text_labels, f.archive = {}, set(), archive
    return f


def sites_of(funcs, callee):
    raw = {}
    for f in funcs:
        for c, off, tuples in pca.call_site_args(f, None):
            raw.setdefault(c, []).append({"caller": f.name, "archive": f.archive, "offset": off, "tuples": tuples})
    return raw


class Census(unittest.TestCase):
    CALLER = [(0, "li a0,7"), (2, "li a1,3"), (4, "auipc ra,0x0@body"), (8, "jalr ra"), (12, "ret")]

    def values(self, funcs, constrained=None):
        raw = sites_of(funcs, "body")
        res = pca.propagate({n: [s for s in v if s["archive"] not in pca.NON_DEFAULT] for n, v in raw.items()},
                            constrained or {})
        return pca.union([t for s in res["body"] for t in s["tuples"]])

    def test_mutated_caller_with_a_new_constant_widens_the_set(self):
        self.assertEqual(self.values([fn("c1", self.CALLER)])[0], [7])
        mutant = [(0, "li a0,9")] + self.CALLER[1:]
        self.assertEqual(self.values([fn("c1", self.CALLER), fn("c2", mutant)])[0], [7, 9])

    def test_cert_test_caller_does_not_widen(self):
        mutant = [(0, "li a0,9")] + self.CALLER[1:]
        self.assertEqual(self.values([fn("c1", self.CALLER), fn("rt", mutant, "librftest.a")])[0], [7])

    def test_paths_keep_their_registers_together(self):
        body = [(0, "beqz a0,10"), (4, "li a0,32"), (6, "li a3,6"), (8, "j 14"),
                (0x10, "li a0,128"), (0x12, "li a3,40"),
                (0x14, "auipc ra,0x0@body"), (0x18, "jalr ra"), (0x1c, "ret")]
        (site,) = sites_of([fn("c1", body)], "body")["body"]
        pairs = sorted((t[0], t[3]) for t in site["tuples"])
        self.assertEqual(pairs, [(32, 6), (128, 40)])  # never (32, 40) or (128, 6)

    def test_pass_through_takes_the_callers_callers_values(self):
        middle = fn("mid", [(0, "auipc ra,0x0@body"), (4, "jalr ra"), (8, "ret")])   # passes its a0 on
        top = fn("top", [(0, "li a0,5"), (2, "auipc ra,0x0@mid"), (6, "jalr ra"), (10, "ret")])
        self.assertEqual(self.values([middle, top], {"mid": True})[0], [5])
        self.assertIsNone(self.values([middle, top], {"mid": False})[0])  # an unconstrained caller: unknown

    def test_section_symbol_plus_addend_resolves_to_the_function(self):
        readelf_s = """
  [ 4] .text.pair        PROGBITS        00000000 000034 000040 00  AX  0   0  2
   Num:    Value  Size Type    Bind   Vis      Ndx Name
     3: 00000000     0 SECTION LOCAL  DEFAULT    4 .text.pair
     5: 00000000    16 FUNC    LOCAL  DEFAULT    4 first
     6: 00000010    48 FUNC    LOCAL  DEFAULT    4 second
"""
        syms, secs = pca.symbols(readelf_s)
        o = pca.Object.__new__(pca.Object)
        o.archive, o.name, o.secs, o.funcs, o.extent, o.bysym = "x.a", "x.o", secs, {}, {}, {}
        for num, value, size, typ, bind, ndx, name in syms:
            sec = secs[int(ndx)]
            o.bysym.setdefault(name, (sec, value))
            if typ == "FUNC":
                o.funcs.setdefault((sec, value), []).append(name)
                o.extent[name] = (sec, value, value + size)
        self.assertEqual(o.resolve(".text.pair", 0, 0x10), ("second", "start"))
        self.assertEqual(o.resolve(".text.pair", 0, 0x14), ("second", "interior"))
        self.assertEqual(o.resolve("g_other", 0, 0), ("g_other", "external"))
        o.relocs = [(".data", 0, "R_RISCV_32", ".text.pair", 0, 0x10)]
        self.assertEqual(pca.address_taken(o, {"address_via_anchor": []}), {"second"})
        o.relocs = [(".data", 0, "R_RISCV_32", ".text.pair", 0, 0x14)]  # interior (a jump table): not an entry
        self.assertEqual(pca.address_taken(o, {"address_via_anchor": []}), set())

    @staticmethod
    def member(readelf_s, relocs=()):
        """A pca.Object from `readelf -sW -SW` text, as the tool builds it, with RELOCS."""
        syms, secs = pca.symbols(readelf_s)
        o = pca.Object.__new__(pca.Object)
        o.archive, o.name, o.secs, o.funcs, o.extent, o.bysym, o.globals = "x.a", "x.o", secs, {}, {}, {}, set()
        for num, value, size, typ, bind, ndx, name in syms:
            if not ndx.isdigit():
                o.bysym.setdefault(name, ("UND", 0))
                continue
            sec = secs[int(ndx)]
            o.bysym.setdefault(name, (sec, value))
            if bind in ("GLOBAL", "WEAK"):
                o.globals.add(name)
            if typ == "FUNC":
                o.funcs.setdefault((sec, value), []).append(name)
                o.extent[name] = (sec, value, value + size)
        o.relocs = list(relocs)
        return o

    def test_cross_member_symbol_plus_addend_lands_on_the_function(self):
        # review 73 M3: `.word rx_agc_reg_opt+0x9a` in another member lands on rx_11b_opt (the next
        # function in phy_reg.o's .iram1); it must mark rx_11b_opt address-taken, not rx_agc_reg_opt
        definer = self.member("""
  [ 4] .iram1            PROGBITS        00000000 000034 000200 00  AX  0   0  2
   Num:    Value  Size Type    Bind   Vis      Ndx Name
     5: 000000a4   154 FUNC    GLOBAL DEFAULT    4 rx_agc_reg_opt
     6: 0000013e   150 FUNC    GLOBAL DEFAULT    4 rx_11b_opt
""")
        user = self.member("""
   Num:    Value  Size Type    Bind   Vis      Ndx Name
     7: 00000000     0 NOTYPE  GLOBAL DEFAULT  UND rx_agc_reg_opt
""", [(".data", 0, "R_RISCV_32", "rx_agc_reg_opt", 0, 0x9a)])
        defs = {"rx_agc_reg_opt": definer, "rx_11b_opt": definer}
        self.assertEqual(pca.address_taken(user, {"address_via_anchor": []}, defs), {"rx_11b_opt"})
        # the pre-fix behaviour (no defining member): only the base symbol, the landing body missed
        self.assertEqual(pca.address_taken(user, {"address_via_anchor": []}), {"rx_agc_reg_opt"})
        # an addend into a function's interior is not an entry
        user.relocs = [(".data", 0, "R_RISCV_32", "rx_agc_reg_opt", 0, 0x10)]
        self.assertEqual(pca.address_taken(user, {"address_via_anchor": []}, defs), set())

    def test_rom_bound_reasons(self):
        ov = {"kept": {"table_init": [], "rom_only": True, "script": "esp32c3.rom.eco3.ld"},
              "slot": {"table_init": ["pp_wdev_funcs"], "rom_only": False, "script": "esp32c3.rom.ld"},
              "plain": {"table_init": [], "rom_only": False, "script": "esp32c3.rom.eco3.ld"}}
        ld = {n: {"esp32c3.rom.eco3.ld"} for n in ("kept", "slot", "plain", "missing")}
        ld["eco7"] = {"esp32c3.rom.eco7.ld"}
        self.assertEqual(pca.rom_bound("kept", ld, ov)["unconstrained"], ["rom_only"])
        self.assertEqual(pca.rom_bound("slot", ld, ov)["unconstrained"], ["rom_table_slot"])
        self.assertEqual(pca.rom_bound("plain", ld, ov)["unconstrained"], [])
        self.assertEqual(pca.rom_bound("missing", ld, ov)["unconstrained"], ["rom_bound_not_overridden"])
        self.assertIsNone(pca.rom_bound("eco7", ld, ov))

    def test_readelf_relocation_lines(self):
        text = """Relocation section '.rela.text.f' at offset 0x0 contains 2 entries:
 Offset     Info    Type                Sym. Value  Symbol's Name + Addend
00000004  0000031a R_RISCV_HI20           00000000   .LANCHOR0 + 1c
00000008  00000013 R_RISCV_CALL_PLT       00000000   phy_x + 0
"""
        self.assertEqual(pca.relocations(text), [(".text.f", 4, "R_RISCV_HI20", ".LANCHOR0", 0, 0x1c),
                                                 (".text.f", 8, "R_RISCV_CALL_PLT", "phy_x", 0, 0)])


class Table(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(TABLE.read_text())

    def test_screen_rows_follow_from_sites_and_live_sets(self):
        for name, row in self.doc["bodies"].items():
            if row["unconstrained"]:
                self.assertIsNone(row["screen"], name)
                continue
            alts = {tuple((k, "addr" if str(t[k]).startswith("addr") else t[k]) for k in row["live"] if t[k] is not None)
                    for s in row["sites"] for t in s["tuples"]}
            want = sorted(([[k, v] for k, v in a] for a in alts), key=repr) if alts and all(alts) else None
            self.assertEqual(row["screen"], want, name)

    def test_anchor_resolution_is_complete(self):
        a = self.doc["anchor_resolution"]
        self.assertEqual((a["calls_unresolved"], a["unrelocated_transfers"]), (0, 0))

    def test_known_rows(self):
        b = self.doc["bodies"]
        # rfcal_txcap: its only caller tx_cap_init passes a0 = 128, a2 = 0 and a stack buffer in a3
        self.assertEqual(b["rfcal_txcap"]["screen"], [[[0, 128], [2, 0], [3, "addr"]]])
        self.assertEqual(b["rom2_tsens_read_init1"]["rom_ld"], ["esp32c3.rom.eco7.ld"])
        # eco3-bound bodies (default REV_MIN 3): caller domain is the ROM-override image (ruling 2026-12-22)
        bound = sorted(k for k, r in b.items() if "esp32c3.rom.eco3.ld" in r["rom_ld"])
        self.assertEqual(len(bound), 28)
        self.assertTrue(all(b[k]["rom_bound"]["override"] for k in bound))
        self.assertNotIn("rom_bound", b["rom2_tsens_read_init1"])          # eco7 only: not default
        self.assertEqual(b["rom_set_chan_reg"]["rom_bound"]["table_init"], [])
        self.assertTrue(b["rom_set_chan_reg"]["screen"])                    # direct callers reach the C
        self.assertIn("rom_only", b["chip726_phyrom_version_num"]["unconstrained"])  # stays on ROM
        # the cert-test caller of set_rx_sense is listed apart; ARG_DOMAIN (hand) still screens it
        self.assertTrue(any(s["archive"] == "librftest.a" for s in b["set_rx_sense"]["non_default_sites"]))
        self.assertIn("idf_source", b["phy_param_track_tot"]["unconstrained"])


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (UnderUv runs these with it)")
class Screen(unittest.TestCase):
    NAME = "rfcal_txcap"   # (a0, a1, a2, a3) in domain: (128, any, 0, an address)

    def screen(self, args, name=None):
        stub = targets._phy_stub_domain(name or self.NAME, ARENA)
        mem = bytes(0x4000)
        args2, out = stub((tuple(a & 0xFFFFFFFF for a in args), mem))
        return out, list(stub.twins)

    def test_case_outside_the_set_is_labelled_with_twins(self):
        out, twins = self.screen((5, 1, 0, ARENA + 0x100))
        self.assertIn("a0 = 0x5", domain_label.reason_of(out) or "")
        self.assertEqual([t[0] for t in twins], [(128, 1, 0, ARENA + 0x100)])
        self.assertIsNone(domain_label.reason_of(twins[0][1]))

    def test_in_domain_case_is_not_labelled(self):
        for a1 in (0, 7, 0xFFFFFFFF):
            out, twins = self.screen((128, a1, 0, ARENA + 0x40))
            self.assertIsNone(domain_label.reason_of(out))
            self.assertEqual(twins, [])

    def test_fixture_fill_is_labelled(self):
        out, _ = self.screen((128, 1, 0))          # a3 left to the fixture fill
        self.assertIn("a3 = fill", domain_label.reason_of(out) or "")

    def test_address_register_twin_points_into_the_callers_frame(self):
        out, twins = self.screen((128, 1, 0, 4))    # a3 must be an address; 4 is not
        self.assertIn("a3 = 0x4", domain_label.reason_of(out) or "")
        self.assertEqual([t[0] for t in twins], [(128, 1, 0, targets.PHY_TWIN_FRAME + 0xC0)])
        self.assertIsNone(domain_label.reason_of(twins[0][1]))

    def test_one_twin_per_tuple(self):
        # phy_delay_cal_phase: (a0, a1) in {64, 80} x {12, 24, 48}, all six from real paths
        out, twins = self.screen((1, 2, 3), "phy_delay_cal_phase")
        self.assertIsNotNone(domain_label.reason_of(out))
        self.assertEqual(sorted(t[0][:2] for t in twins), [(a, b) for a in (64, 80) for b in (12, 24, 48)])

    def test_control_without_the_row_the_bad_case_passes(self):
        rows = dict(targets._PHY_ARGS or json.loads(TABLE.read_text())["bodies"])
        rows.pop(self.NAME)
        with mock.patch.object(targets, "_PHY_ARGS", rows):
            out, twins = self.screen((5, 1, 0, ARENA + 0x100))
        self.assertIsNone(domain_label.reason_of(out))

    def test_control_mutated_caller_admits_the_case(self):
        rows = dict(json.loads(TABLE.read_text())["bodies"])
        row = dict(rows[self.NAME])
        row["screen"] = row["screen"] + [[[0, 5], [2, 0], [3, "addr"]]]   # a caller now passes a0 = 5
        rows[self.NAME] = row
        with mock.patch.object(targets, "_PHY_ARGS", rows):
            out, _ = self.screen((5, 1, 0, ARENA + 0x100))
        self.assertIsNone(domain_label.reason_of(out))


class UnderUv(unittest.TestCase):
    def test_screen_with_pinned_unicorn(self):
        if HAVE_UNICORN:
            self.skipTest("unicorn importable: Screen ran directly")
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_phy_arg_domain.Screen"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        for n in [n for n in dir(Screen) if n.startswith("test_")]:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            self.assertTrue(line.endswith(" ok"), (n, line))


class Regenerate(unittest.TestCase):
    def test_table_equals_the_tool_output(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "t.json"
            subprocess.run(["python3", "-B", str(ROOT / "tools/phy_caller_args.py"), "--out", str(out)],
                           check=True, capture_output=True, text=True, timeout=1800)
            self.assertEqual(json.loads(out.read_text()), json.loads(TABLE.read_text()))


_needs.apply(globals())

if __name__ == "__main__":
    unittest.main()
