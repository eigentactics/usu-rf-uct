# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""graded_built_audit: the source the ledger grades must be the source the firmware compiles."""
from unittest import mock
import json
from pathlib import Path
import tempfile
import unittest

import graded_built_audit as audit

# The six integration.cmake lines 3ffa5ed6 changed. Before it, the flash build compiled the
# rate_helpers/ copy of each while the ledger (and the emulator) graded btdm_flash_helpers/.
# The first four are the fixes of #45, #46, #47 and f_hci_le_set_ext_scan_rsp_data_cmd_handler,
# whose flash copies the ledger already graded; 3ffa5ed6 added the last two flash copies.
PRE_FIX = ("f_lld_adv_rep_ind_handler_hack", "ll_connection_param_rsp_handler",
           "r_lld_init_process_pkt_rx_adv_ext_ind", "f_hci_le_set_ext_scan_rsp_data_cmd_handler",
           "r_flash_identify", "r_lld_scan_process_pkt_rx_ext_adv")
FLASH = {"bt": True, "flash": True, "mesh": False, "mesh_lc": False}
WIFI = {"bt": False, "flash": False, "mesh": False, "mesh_lc": False}
RH, BF = "targets/esp32c3/baseline/main/rate_helpers", "targets/esp32c3/baseline/main/btdm_flash_helpers"


def pre_fix_cmake():
    text = audit.CMAKE.read_text()
    for name in PRE_FIX:
        line = f'"${{C3_BTDM_SRC_DIR}}/{name}.c"'
        assert text.count(line) == 1, name
        text = text.replace(line, f'"${{C3_RATE_SOURCE_DIR}}/{name}.c"')
    return text


class StaticTest(unittest.TestCase):
    def test_pre_fix_flash_build_mismatches(self):
        report = audit.audit_static(audit.ledger_entries(), True, pre_fix_cmake(), slots=False)
        got = {m["key"]: (m["ledger"], m["built"]) for m in report["found"]["mismatch"]}
        self.assertEqual(got, {f"btdm_flash::{n}": (f"{BF}/{n}.c", f"{RH}/{n}.c") for n in PRE_FIX})
        self.assertFalse(report["found"].get("not_built"))

    def test_current_tree_is_clean(self):
        # The flash ROM-table slot check (empty_slot, unresolved_new) is test_rom_table_slots.py's.
        for flash in (True, False):
            report = audit.audit_static(audit.ledger_entries(), flash, audit.CMAKE.read_text(), slots=False)
            for kind in audit.FAILING:
                self.assertEqual(report["found"].get(kind, []), [], (flash, kind))
            self.assertGreater(len(report["found"]["linked"]), 1000)

    def test_cmake_sources(self):
        text = '"${C3_BTDM_SRC_DIR}/a.c"\n"${C3_RATE_SOURCE_DIR}/b.c"\n' \
               '"${CMAKE_CURRENT_LIST_DIR}/../../targets/esp32c3/baseline/main/c.c"\n"${C3_BTDM_SRC_DIR}/*.c"\n'
        self.assertEqual(audit.cmake_sources(text, True, ["d"]),
                         {f"{BF}/a.c", f"{RH}/b.c", "targets/esp32c3/baseline/main/c.c", f"{RH}/d.c"})
        self.assertIn(f"{RH}/a.c", audit.cmake_sources(text, False))


class BuildModeTest(unittest.TestCase):
    """compare() with what a build yields: compile_commands.json sources and ELF owners."""

    def test_pre_fix_elf(self):
        # The removed-flash ELF before 3ffa5ed6: DWARF puts #46's symbol in rate_helpers/.
        name = "ll_connection_param_rsp_handler"
        entries = [(f"btdm_flash::{name}", name, "btdm_flash", f"{BF}/{name}.c"),
                   (name, name, "btdm", f"{RH}/{name}.c")]  # the IRAM entry: not in this variant
        found, _ = audit.compare(entries, FLASH, {f"{RH}/{name}.c"}, {name: {f"{RH}/{name}.c"}})
        self.assertEqual(found["mismatch"], [{"key": f"btdm_flash::{name}", "ledger": f"{BF}/{name}.c",
                                              "built": f"{RH}/{name}.c"}])
        fixed, _ = audit.compare(entries, FLASH, {f"{BF}/{name}.c"}, {name: {f"{BF}/{name}.c"}})
        self.assertEqual(fixed["linked"], [f"btdm_flash::{name}"])
        self.assertFalse(fixed.get("mismatch"))

    def test_two_candidates(self):
        entries = [("btdm_flash::f", "f", "btdm_flash", f"{BF}/f.c")]
        found, _ = audit.compare(entries, FLASH, {f"{BF}/f.c", f"{RH}/f.c"}, {"f": {f"{BF}/f.c"}})
        self.assertEqual(found["two_candidates"][0]["compiled"], [f"{BF}/f.c", f"{RH}/f.c"])

    def test_retail_wins_when_source_not_compiled(self):
        entries = [("g", "g", "wifi", f"{RH}/g.c")]
        found, _ = audit.compare(entries, WIFI, set(), {"g": {None}})
        self.assertEqual(found["not_built"], [{"key": "g", "ledger": f"{RH}/g.c"}])
        found, _ = audit.compare(entries, WIFI, {f"{RH}/g.c"}, {"g": {None}})
        self.assertEqual(found["not_c"], ["g"])  # compiled but lost the link: link_owners' case

    def test_clone_thunk_rom_absent(self):
        entries = [("h.isra.0", "h.isra.0", "wifi", f"{RH}/h.c"), ("r", "r", "wifi", f"{RH}/r.c"),
                   ("z", "z", "wifi", f"{RH}/z.c")]
        owners = {"h.isra.0": {f"{RH}/h_data.c"}, "h": {f"{RH}/h.c"}, "r": {audit.ROM}}
        found, _ = audit.compare(entries, WIFI, {f"{RH}/h.c", f"{RH}/h_data.c", f"{RH}/r.c"}, owners)
        self.assertEqual(found["linked_via_base"], ["h.isra.0"])
        self.assertEqual(found["rom"], ["r"])
        self.assertEqual(found["absent"], [{"key": "z", "ledger": f"{RH}/z.c"}])
        for kind in audit.FAILING:
            self.assertFalse(found.get(kind))

    def test_runs_from_must_match_rom_and_stub_classes(self):
        found = {"rom": ["r", "s"], "stub": ["z"], "linked": ["c", "o"]}
        ledger = {"r": {"runs_from": "rom"}, "s": {}, "z": {"runs_from": "rom"}, "c": {}, "o": {"runs_from": "rom"}}
        bad = audit.runs_from_findings(found, ledger, overridden=False)
        self.assertEqual([b["key"] for b in bad], ["s", "z", "o"])
        bad = audit.runs_from_findings(found, ledger, overridden=True)  # the override links the C
        self.assertEqual([b["key"] for b in bad], ["s", "z"])
        self.assertIn("runs_from", audit.FAILING)

    def test_variant_selection(self):
        self.assertTrue(audit.applies("btdm_flash", FLASH))
        self.assertFalse(audit.applies("btdm", FLASH))
        self.assertFalse(audit.applies("ble_mesh", FLASH))
        self.assertTrue(audit.applies("wifi", WIFI))
        self.assertEqual(audit.sdkconfig_variant("CONFIG_BT_ENABLED=y\nCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=y\n"),
                         FLASH)

    def test_selected_rust_source_replaces_only_its_c_ledger_source(self):
        entries = [("r", "r", "wifi", f"{RH}/r.c"), ("c", "c", "wifi", f"{RH}/c.c")]
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "rust.json"
            ledger.write_text(json.dumps({"entries": {"r": {"source": "targets/esp32c3/rust/src/lib.rs"}}}))
            got, objects, sources = audit.rust_sources(entries, ["r"], ledger)
        self.assertEqual(got, [("r", "r", "wifi", "targets/esp32c3/rust/src/lib.rs"), entries[1]])
        self.assertEqual(objects, {"r.o": "targets/esp32c3/rust/src/lib.rs"})
        self.assertEqual(sources, {"targets/esp32c3/rust/src/lib.rs"})


READELF_INFO = """\
  Compilation Unit @ offset 0x0:
 <0><b>: Abbrev Number: 1 (DW_TAG_compile_unit)
    <11>   DW_AT_name        : (indirect string, offset: 0x10): /r/targets/esp32c3/baseline/main/btdm_flash_helpers/f.c
    <15>   DW_AT_comp_dir    : (indirect string, offset: 0x20): /r/build/esp-idf/main
  Compilation Unit @ offset 0x40:
 <0><4b>: Abbrev Number: 1 (DW_TAG_compile_unit)
    <51>   DW_AT_name        : rel.c
    <55>   DW_AT_comp_dir    : /r/targets/esp32c3/baseline/main
"""
READELF_ARANGES = """\
  Offset into .debug_info:  0
    Address    Length
    42000020 00000036
    00000000 00000000
  Offset into .debug_info:  0x40
    Address    Length
    42000100 00000010
"""


class DwarfParseTest(unittest.TestCase):
    def test_names_and_ranges(self):
        with mock.patch.object(audit.subprocess, "check_output", return_value=READELF_INFO):
            self.assertEqual(audit.cu_names("x.elf"), {0: "/r/targets/esp32c3/baseline/main/btdm_flash_helpers/f.c",
                                                       0x40: "/r/targets/esp32c3/baseline/main/rel.c"})
        with mock.patch.object(audit.subprocess, "check_output", return_value=READELF_ARANGES):
            self.assertEqual(audit.cu_ranges("x.elf"), [(0x42000020, 0x42000056, 0), (0x42000100, 0x42000110, 0x40)])


class SameNameStaticTest(unittest.TestCase):
    """A file-local static of the same name in another source is not the ledger body."""
    def test_static_owner_reads_as_unlinked_not_mismatch(self):
        entries = [("timer_stop", "timer_stop", "wifi", f"{RH}/timer_stop.c")]
        compiled = {f"{RH}/timer_stop.c", f"{RH}/sta_try_sa_query_process.c"}
        owners = {"timer_stop": {f"{RH}/sta_try_sa_query_process.c"}}
        with mock.patch.object(audit, "static_only", lambda src, sym, root=None: "sta_try" in src):
            found, _ = audit.compare(entries, WIFI, compiled, owners)
        self.assertEqual(found.get("mismatch", []), [])
        self.assertEqual(found.get("unlinked"), ["timer_stop"])
        # A global of the same name elsewhere is still a mismatch.
        with mock.patch.object(audit, "static_only", lambda src, sym, root=None: False):
            found, _ = audit.compare(entries, WIFI, compiled, owners)
        self.assertEqual([m["key"] for m in found["mismatch"]], ["timer_stop"])


class NoSourceTest(unittest.TestCase):
    """Every function entry names its source, or is on graded_built_allowlist.json (ledger-truth)."""
    def check(self, entries, allowed):
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            ledger, allow = Path(tmp) / "ledger.json", Path(tmp) / "allow.json"
            ledger.write_text(json.dumps({"entries": entries}))
            allow.write_text(json.dumps({"entries": allowed}))
            return audit.no_source(ledger, allow)

    def test_missing_source_fails_unless_allowlisted(self):
        entries = {"a": {"source": f"{RH}/a.c"}, "b": {}, "c": {}}
        self.assertEqual(self.check(entries, {}), (["b", "c"], []))
        self.assertEqual(self.check(entries, {"c": "reason"}), (["b"], []))

    def test_stale_allowlist_entries_fail(self):
        entries = {"a": {"source": f"{RH}/a.c"}}
        self.assertEqual(self.check(entries, {"a": "reason", "gone": "reason"}), ([], ["a", "gone"]))

    def test_repository_ledger_has_no_unlisted_sourceless_entry(self):
        missing, stale = audit.no_source()
        self.assertEqual((missing[:5], stale), ([], []))


if __name__ == "__main__":
    unittest.main()


class StagedOriginsTest(unittest.TestCase):
    """A build may compile a byte-for-byte copy of a ledger source (C3_FREE_BSS_SOURCE ->
    free_bss_candidate.c). The diagnostic stages it under BUILD/esp-idf/main; an app-ab build
    (bench/app-ab/ours.cmake) stages it at the build root. Both count as the ledger source; a copy
    that differs does not, so the audit still reports it as a mismatch."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = "targets/esp32c3/baseline/main/free_bss_info.c"
        (self.root / self.source).parent.mkdir(parents=True)
        (self.root / self.source).write_text("int free_bss_info(void) { return 0; }\n")
        self.build = self.root / "local/app/ours"
        (self.build / "esp-idf/main").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def staged(self, where, text=None):
        copy = where / "free_bss_candidate.c"
        copy.write_text(text if text is not None else (self.root / self.source).read_text())
        out, _ = audit.staged_origins(self.build, self.root, {self.source})
        return out.get(str(copy.relative_to(self.root)))

    def test_diagnostic_staging(self):
        self.assertEqual(self.staged(self.build / "esp-idf/main"), self.source)

    def test_app_ab_build_root_staging(self):
        self.assertEqual(self.staged(self.build), self.source)

    def test_modified_app_ab_copy_is_still_a_mismatch(self):
        self.assertIsNone(self.staged(self.build, "int free_bss_info(void) { return 1; }\n"))


class SourceRootTest(unittest.TestCase):
    """The repository is found from the build's CMake project however deep an app-ab OUT_DIR is."""

    def build_at(self, root, project):
        build = project.parent / "ours"
        build.mkdir(parents=True)
        (build / "CMakeCache.txt").write_text(f"CMAKE_HOME_DIRECTORY:INTERNAL={project}\n")
        return build

    def test_diagnostic_and_app_ab_depths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "ledger").mkdir(parents=True)
            (root / "ledger/esp32c3.json").write_text("{}")
            (root / "targets/esp32c3/baseline").mkdir(parents=True)
            diag = root / "targets/esp32c3/baseline"
            (diag / "CMakeCache.txt").write_text(f"CMAKE_HOME_DIRECTORY:INTERNAL={diag}\n")
            self.assertEqual(audit.source_root(diag), root.resolve())
            for out in ("local/a", "local/coex-check/a", "x/y/z/w"):
                project = root / out / "project"
                project.mkdir(parents=True)
                self.assertEqual(audit.source_root(self.build_at(root, project)), root.resolve(), out)
