# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""graded_built_audit --static flash: shim vs verifier maps (#1462) and slot targets (#1413).

(A) shim_map: a slot btdm_flash_rom_tables.c and verify_btdm_flash's IP/MOD/PLF_MAP both set must
name the same function, or carry a reasoned slot_target_allowlist.json entry.
(B) slot_target: the shim's function at each constant slot the btdm_flash C calls must be a callee of
the flash retail body of the same name: direct, through a .part split, by address, or inlined as a
trivial getter. Evidence: evidence/ledger-truth-04/slot-target.md.

The matcher is tested on a synthetic archive index everywhere; the real-tree and mutant tests need
the pinned libbtdm_app_flash.a (IDF_PATH) and gcc -E, and skip without them.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import queue as _stdlib_queue

_saved_path = list(sys.path)
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import graded_built_audit as audit
    import rom_table_slots as slots
finally:
    sys.path[:] = _saved_path
    sys.modules["queue"] = _stdlib_queue

ROOT = slots.ROOT
SHIM = ROOT / "targets/esp32c3/baseline/main/btdm_flash_rom_tables.c"
SOURCE = "targets/esp32c3/baseline/main/rate_helpers/coex_lld_scan_stop.c"  # calls r_plf_funcs_p[47]
SLOT47 = "    [47] = (void *)r_emi_get_mem_addr_by_offset, /* 0x40000ccc r_emi_get_mem_addr_by_offset */\n"
NEED_TREE = "needs gcc -E and the pinned libbtdm_app_flash.a (IDF_PATH)"


def flash(**slot_args):
    return audit.audit_static(audit.ledger_entries(), True, audit.CMAKE.read_text(), **slot_args)["found"]


def tree_ready():
    return slots._compiler() is not None and slots.flash_archive() is not None


def keyed(items):
    return {(i["body"], i["table"], i["offset"], i["target"]) for i in items}


# A synthetic archive index: body calls f directly, its split body.part.0 calls g, it calls h's split
# (local to the member, as gcc emits it), takes cb's address, and reads the anchor that getter returns;
# b.o has a same-named local anchor, which must not match.
FAKE = {
    "funcs": {
        ("a.o", "body"): {"size": 40, "bind": "GLOBAL", "relocs": [
            ("R_RISCV_CALL", "f", 0), ("R_RISCV_CALL", "body.part.0", 0), ("R_RISCV_CALL", "h.part.0", 0),
            ("R_RISCV_HI20", "cb", 0), ("R_RISCV_LO12_I", "cb", 0)]},
        ("a.o", "body.part.0"): {"size": 30, "bind": "LOCAL", "relocs": [
            ("R_RISCV_CALL", "g", 0), ("R_RISCV_HI20", ".LANCHOR0", 0), ("R_RISCV_LO12_I", ".LANCHOR0", 8)]},
        ("a.o", "getter"): {"size": 10, "bind": "GLOBAL", "relocs": [
            ("R_RISCV_HI20", ".LANCHOR0", 0), ("R_RISCV_LO12_I", ".LANCHOR0", 0)]},
        ("b.o", "other_getter"): {"size": 10, "bind": "GLOBAL", "relocs": [
            ("R_RISCV_HI20", ".LANCHOR0", 0), ("R_RISCV_LO12_I", ".LANCHOR0", 0)]},
        ("b.o", "big"): {"size": 40, "bind": "GLOBAL", "relocs": [
            ("R_RISCV_HI20", ".LANCHOR0", 0), ("R_RISCV_LO12_I", ".LANCHOR0", 0)]},
        ("a.o", "h.part.0"): {"size": 20, "bind": "LOCAL", "relocs": []},
        ("a.o", "h"): {"size": 20, "bind": "GLOBAL", "relocs": [("R_RISCV_CALL", "h.part.0", 0)]},
        ("d.o", "f"): {"size": 4, "bind": "GLOBAL", "relocs": []},
        ("d.o", "g"): {"size": 4, "bind": "GLOBAL", "relocs": []},
        ("d.o", "cb"): {"size": 4, "bind": "GLOBAL", "relocs": []},
        ("d.o", "unrelated"): {"size": 4, "bind": "GLOBAL", "relocs": []},
    },
    "locals": {"a.o": {"body.part.0", "h.part.0", ".LANCHOR0"}, "b.o": {".LANCHOR0"}, "d.o": set()},
    "globals": {n: (m, n) for m, n in [("a.o", "body"), ("a.o", "getter"), ("b.o", "other_getter"), ("b.o", "big"),
                                       ("a.o", "h"), ("d.o", "f"), ("d.o", "g"), ("d.o", "cb"), ("d.o", "unrelated")]},
}


class MatcherTest(unittest.TestCase):
    def test_each_way_a_callee_matches(self):
        cases = {"f": "direct", "g": "split", "h": "split", "cb": "address", "getter": "inlined",
                 "other_getter": None, "big": None, "unrelated": None}
        for target, how in cases.items():
            self.assertEqual(slots.classify_target(FAKE, "body", target)[0], how, target)
        self.assertEqual(slots.body_parts(FAKE, "body"), [("a.o", "body"), ("a.o", "body.part.0")])
        self.assertEqual(slots.classify_target(FAKE, "missing", "f")[0], "no_body")
        self.assertEqual(slots.getter_anchor(FAKE, "getter"), ("a.o", ".LANCHOR0"))
        self.assertIsNone(slots.getter_anchor(FAKE, "big"))  # too long to be a trivial getter

    def test_findings_and_allowlist(self):
        ref = {"source": "s.c", "table": "r_ip_funcs_p", "offset": 8, "form": "direct", "expression": "e",
               "file": "s.c", "line": 1}
        shim = {("r_ip_funcs_p", 8): "unrelated"}
        entry = {"source": "s.c", "table": "r_ip_funcs_p", "offset": 8, "target": "unrelated"}
        with tempfile.TemporaryDirectory() as tmp:
            allow = Path(tmp) / "allow.json"
            allow.write_text(json.dumps({"slot_target": [dict(entry, reason="")]}))
            found = slots.slot_target_findings([ref], shim, {"s.c": "body"}, FAKE, allow)
            self.assertEqual(len(found["slot_target"]), 1)
            self.assertEqual(found["slot_target_allowlist"][0]["why"], "no written reason")
            allow.write_text(json.dumps({"slot_target": [dict(entry, reason="config-scoped: ...")]}))
            found = slots.slot_target_findings([ref], shim, {"s.c": "body"}, FAKE, allow)
            self.assertEqual((found["slot_target"], found["slot_target_allowlist"]), ([], []))
            found = slots.slot_target_findings([ref], {("r_ip_funcs_p", 8): "f"}, {"s.c": "body"}, FAKE, allow)
            self.assertEqual(len(found["slot_target_direct"]), 1)
            self.assertEqual(found["slot_target_allowlist"][0]["why"], "matches no unmatched slot target")


class ShimMapTest(unittest.TestCase):
    def test_real_tree_differs_only_where_allowlisted(self):
        found = slots.shim_map_findings(slots.shim_slots(), slots.verifier_maps())
        self.assertEqual((found["shim_map"], found["shim_map_allowlist"]), ([], []))
        self.assertEqual(len(found["shim_map_both"]), 928)
        self.assertEqual({(i["index"], i["shim"], i["map"]) for i in found["shim_map_allowed"]}, {
            (148, "r_lld_hw_cca_isr", "r_lld_hw_cca_isr_eco"), (172, "r_lld_sw_cca_isr", "r_lld_sw_cca_isr_eco")})
        for entry in json.loads(slots.TARGET_ALLOWLIST.read_text())["shim_map"]:
            self.assertTrue(entry["reason"].strip() and entry["owner"].strip() and entry["verdict"].strip())

    def test_shim_edit_breaks_it(self):
        shim = SHIM.read_text()
        self.assertEqual(shim.count(SLOT47), 1)
        mutant = shim.replace(SLOT47, "    [47] = (void *)r_assert_err,\n")
        found = slots.shim_map_findings(slots.shim_slots(mutant), slots.verifier_maps())
        self.assertEqual([(i["table"], i["index"], i["shim"], i["map"]) for i in found["shim_map"]],
                         [("r_plf_funcs_p", 47, "r_assert_err", "r_emi_get_mem_addr_by_offset")])
        self.assertIn("shim_map", audit.FAILING)

    def test_fixed_side_leaves_a_stale_entry(self):
        # Correcting a side (here the shim to the map's _eco) must also drop the allowlist entry.
        shim = SHIM.read_text()
        line = next(t for t in shim.split("\n") if t.startswith("    [148] = (void *)r_lld_hw_cca_isr,"))
        mutant = shim.replace(line, "    [148] = (void *)r_lld_hw_cca_isr_eco,")
        found = slots.shim_map_findings(slots.shim_slots(mutant), slots.verifier_maps())
        self.assertEqual(found["shim_map"], [])
        self.assertEqual([(i["key"], i["why"]) for i in found["shim_map_allowlist"]],
                         [("r_ip_funcs_p[148]", "matches no shim/map difference")])

    def test_without_the_allowlist_both_cca_slots_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "allow.json"
            empty.write_text("{}")
            found = slots.shim_map_findings(slots.shim_slots(), slots.verifier_maps(), empty)
        self.assertEqual(sorted(i["index"] for i in found["shim_map"]), [148, 172])

    def test_main_maps_fail_ip_378_and_422(self):
        # Fail-first for the IP_MAP fix (#1474): before it, wave59 named the dead r_ip_funcs_ro
        # defaults at ip[378] and ip[422] where flash retail calls the _hack functions. Those maps,
        # against the allowlist without its two former entries, fail; the fixed maps pass.
        before = dict(slots.verifier_maps())
        self.assertEqual((before[("r_ip_funcs_p", 1512)], before[("r_ip_funcs_p", 1688)]),
                         ("r_llc_con_upd_param_in_range_hack", "r_llc_start_eco_hack"))
        before.update({("r_ip_funcs_p", 1512): "r_llc_con_upd_param_in_range", ("r_ip_funcs_p", 1688): "r_llc_start"})
        found = slots.shim_map_findings(slots.shim_slots(), before)
        self.assertEqual([(i["index"], i["shim"], i["map"]) for i in found["shim_map"]],
                         [(378, "r_llc_con_upd_param_in_range_hack", "r_llc_con_upd_param_in_range"),
                          (422, "r_llc_start_eco_hack", "r_llc_start")])
        self.assertEqual(slots.shim_map_findings(slots.shim_slots(), slots.verifier_maps())["shim_map"], [])

    def test_every_named_verifier_slot_has_a_stub(self):
        # verify_btdm_flash fills a slot with ADDR_MAP.get(MAP name, rom_slot_fallback). Before the
        # fix ip[378] named r_llc_con_upd_param_in_range, which the flash archive does not define and
        # CALLBACKS has no stub for: a C caller through r_ip_funcs_p[1512 / 4] reached
        # rom_slot_fallback while flash retail calls r_llc_con_upd_param_in_range_hack.
        stubs = slots.verifier_stubs()
        self.assertEqual(stubs[("r_ip_funcs_p", 1512)], "r_llc_con_upd_param_in_range_hack")
        self.assertEqual(stubs[("r_ip_funcs_p", 1688)], "r_llc_start_eco_hack")
        self.assertEqual([k for k, v in stubs.items() if v == "rom_slot_fallback"], [])
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "wave59_callbacks.py"
            old.write_text(slots.WAVE59.read_text().replace(
                "378: 'r_llc_con_upd_param_in_range_hack',", "378: 'r_llc_con_upd_param_in_range',"))
            self.assertEqual(slots.verifier_stubs(old)[("r_ip_funcs_p", 1512)], "rom_slot_fallback")


@unittest.skipUnless(tree_ready(), NEED_TREE)
class RealTreeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.found = flash()

    def test_real_tree_passes(self):
        for kind in slots.SLOT_FAILING:
            self.assertEqual(self.found[kind], [], kind)
        self.assertEqual(self.found["slot_target_notes"], [])
        matched = sum(len(self.found[f"slot_target_{h}"]) for h in ("direct", "split", "address", "inlined"))
        self.assertEqual(matched + len(self.found["slot_target_allowed"]), len(self.found["slot_filled"]))
        self.assertGreater(len(self.found["slot_target_direct"]), 1900)

    def test_regression_cases(self):
        # coord-5's slot-target review (#1416/#1436): inlined getter and callee split match ...
        self.assertTrue({("r_lld_adv_start_hook", "r_ip_funcs_p", 2324, "r_ble_ll_qa_config_get"),
                         ("r_lld_adv_ext_pkt_prepare_set_hack", "r_ip_funcs_p", 2324, "r_ble_ll_qa_config_get")}
                        <= keyed(self.found["slot_target_inlined"]))
        self.assertTrue({("r_rwip_init", "r_modules_funcs_p", 648, "r_rwip_wlcoex_set"),
                         ("r_rwip_reset", "r_modules_funcs_p", 648, "r_rwip_wlcoex_set")}
                        <= keyed(self.found["slot_target_split"]))
        # ... and the config-scoped CCA slot is allowlisted, not matched.
        self.assertEqual(keyed(self.found["slot_target_allowed"]),
                         {("r_ble_sw_cca_check_isr", "r_ip_funcs_p", 688, "r_lld_sw_cca_isr")})

    def test_without_the_allowlist_cca_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "allow.json"
            empty.write_text("{}")
            found = flash(target_allowlist=empty)
        self.assertEqual(keyed(found["slot_target"]), {("r_ble_sw_cca_check_isr", "r_ip_funcs_p", 688, "r_lld_sw_cca_isr")})
        self.assertEqual(len(found["shim_map"]), 2)

    def test_source_edit_breaks_it(self):
        # coex_lld_scan_stop calls plf[47] (r_emi_get_mem_addr_by_offset); plf[0] holds
        # r_get_stack_usage, a filled slot its flash retail body never reaches.
        mutant = (ROOT / SOURCE).read_text().replace("r_plf_funcs_p[47]", "r_plf_funcs_p[0]")
        found = flash(override={SOURCE: mutant})
        self.assertEqual(found["empty_slot"], [])
        self.assertEqual(keyed(found["slot_target"]),
                         {("coex_lld_scan_stop", "r_plf_funcs_p", 0, "r_get_stack_usage")})

    def test_shim_edit_breaks_it(self):
        mutant = SHIM.read_text().replace(SLOT47, "    [47] = (void *)r_get_stack_usage,\n")
        found = flash(shim_text=mutant)
        hits = keyed(found["slot_target"])
        self.assertIn(("coex_lld_scan_stop", "r_plf_funcs_p", 188, "r_get_stack_usage"), hits)
        self.assertEqual({h[3] for h in hits}, {"r_get_stack_usage"})
        self.assertEqual([(i["index"], i["shim"]) for i in found["shim_map"]], [(47, "r_get_stack_usage")])

    def test_unpinned_archive_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "libbtdm_app_flash.a"
            fake.write_bytes(b"!<arch>\n")
            found = slots.audit_targets([], {}, {}, maps={}, archive=fake)
        self.assertEqual(len(found["slot_target_archive"]), 1)


if __name__ == "__main__":
    unittest.main()
