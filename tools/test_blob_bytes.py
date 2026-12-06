# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""blob_bytes.py: per-archive bytes, and the --inventory view (fixtures/archive-out-01), on a synthetic map."""
import runpy
import unittest
from pathlib import Path

blob = runpy.run_path(str(Path(__file__).resolve().parent / "app-ab" / "blob_bytes.py"), run_name="test_blob_bytes")
scan, archive_view, archive_key, pinned = blob["scan"], blob["archive_view"], blob["archive_key"], blob["pinned"]

IDF = "$IDF_PATH/components"
NET = "wifi-abi/0123/libnet80211.a"
OTBR = "wifi-abi/otbr-4567/libopenthread_br.a"
MESH_LC = f"{IDF}/bt/esp_ble_mesh/lib/lib/esp32c3/log_compressed/libble_mesh.a"

# Shaped like GNU ld's -Map output: the member table, discarded sections, then the memory map
# (LOAD lines, an input section whose name is too long for its column, and the cross reference).
MAP = f"""Archive member included to satisfy reference by file (symbol)

{NET}(ieee80211.o)
                              esp-idf/main/libmain.a(ic.c.obj) (g_ic)
{NET}(ieee80211_scan.o)
                              esp-idf/main/libmain.a(scan.c.obj) (gScanStruct)
{OTBR}(otbr_api.o)
                              esp-idf/openthread/libopenthread.a(x.cpp.obj) (otbr_init)
{MESH_LC}(adv.o)
                              esp-idf/main/libmain.a(m.c.obj) (bt_mesh_adv)
esp-idf/esp_wifi/libesp_wifi.a(wifi_init.c.obj)
                              (esp_wifi_init)

Discarded input sections

 .text.otbr_init
                0x00000000       0x40 {OTBR}(otbr_api.o)
 .rodata.otbr_tab
                0x00000000       0x10 {OTBR}(otbr_api.o)
 .text.ieee80211_unused
                0x00000000       0x20 {NET}(ieee80211.o)
 .text.idf_only 0x00000000       0x99 esp-idf/esp_wifi/libesp_wifi.a(wifi_init.c.obj)

Memory Configuration

Name             Origin             Length             Attributes
iram0_0_seg      0x4037c000         0x00064000         xr

Linker script and memory map

LOAD esp-idf/main/libmain.a
LOAD {NET}
LOAD {OTBR}
LOAD {MESH_LC}
LOAD {NET}
LOAD {IDF}/esp_phy/lib/esp32c3/libphy.a

.dram0.bss      0x3fc90000      0x400
 .bss.g_ic      0x3fc90000      0x2f8 {NET}(ieee80211.o)
 .bss.gScanStruct_with_a_very_long_name
                0x3fc902f8      0x11c {NET}(ieee80211_scan.o)
 .bss.main_only 0x3fc90414       0x10 esp-idf/main/libmain.a(ic.c.obj)
 .text.bt_mesh_adv
                0x42000000       0x30 {MESH_LC}(adv.o)
 .comment       0x00000000       0x10 {NET}(ieee80211.o)

Cross Reference Table

g_ic          {NET}(ieee80211.o)
"""


class BlobBytesInventory(unittest.TestCase):
    def test_archive_keys_follow_link_owners(self):
        self.assertEqual(archive_key(NET), "libnet80211.a")
        self.assertEqual(archive_key(MESH_LC), "log_compressed/libble_mesh.a")
        keys = pinned()
        self.assertEqual(len(keys), 17)
        self.assertEqual(len(set(keys)), 17)
        self.assertIn("log_compressed/libble_mesh.a", keys)

    def test_scan_totals_and_sections(self):
        sections = []
        totals, code, members = scan(MAP, sections)
        self.assertEqual(totals["libnet80211.a"]["bss"], 0x2f8 + 0x11c)
        self.assertEqual(totals["libble_mesh.a"]["code"], 0x30)
        self.assertNotIn("libmain.a", totals)          # our C is never counted
        self.assertEqual(members[("libnet80211.a", "ieee80211.o")]["sections"], 1)   # .comment skipped
        self.assertEqual({(s["archive"], s["section"]) for s in sections},
                         {("libnet80211.a", ".bss.g_ic"),
                          ("libnet80211.a", ".bss.gScanStruct_with_a_very_long_name"),
                          ("log_compressed/libble_mesh.a", ".text.bt_mesh_adv")})

    def test_archive_view_levels(self):
        keys = ["libnet80211.a", "libopenthread_br.a", "libphy.a", "libpp.a", "log_compressed/libble_mesh.a"]
        view = archive_view(MAP, keys)
        # On the link line: the start-group repeat of NET counts once; libpp is not loaded at all.
        self.assertEqual(view["libnet80211.a"]["loaded"], [NET])
        self.assertEqual(view["libphy.a"]["loaded"], [f"{IDF}/esp_phy/lib/esp32c3/libphy.a"])
        self.assertEqual(view["libpp.a"]["loaded"], [])
        # Pulled in by the linker, whether or not any section survives --gc-sections.
        self.assertEqual(view["libnet80211.a"]["pulled"], {"ieee80211.o", "ieee80211_scan.o"})
        self.assertEqual(view["libopenthread_br.a"]["pulled"], {"otbr_api.o"})
        self.assertEqual(view["log_compressed/libble_mesh.a"]["pulled"], {"adv.o"})
        # Discarded: the otbr member is pulled and then dropped whole; ESP-IDF's own section is not counted.
        self.assertEqual((view["libopenthread_br.a"]["discarded_sections"],
                          view["libopenthread_br.a"]["discarded_bytes"]), (2, 0x50))
        self.assertEqual(view["libnet80211.a"]["discarded_bytes"], 0x20)
        self.assertEqual(view["libphy.a"]["pulled"], set())


class RequireOut(unittest.TestCase):
    def run_main(self, build, *archives):
        # The synthetic map pulls retail members, so the merged-string check needs an ELF and the
        # toolchain (it fails closed without them; MergedStrings covers that). Here it finds none.
        import contextlib, io, sys
        g = blob["main"].__globals__
        saved = (sys.argv, g["find_merged_retail"], g["shutil"])

        class Which:
            @staticmethod
            def which(_):
                return "/usr/bin/true"
        (Path(build) / "c3_diagnostic.elf").write_bytes(b"\x7fELF")
        g["find_merged_retail"], g["shutil"] = (lambda build, map_text, elf: []), Which
        sys.argv = ["blob_bytes.py", str(build), "--require-out", *archives]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = blob["main"]()
        finally:
            sys.argv, g["find_merged_retail"], g["shutil"] = saved
        return code, out.getvalue()

    def test_require_out(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "c3_diagnostic.map").write_text(MAP)
            # libpp: never loaded, pulled or linked -> out.
            self.assertEqual(self.run_main(tmp, "libpp.a")[0], 0)
            # libnet80211: LOADed, pulled and linked -> fails, naming each level.
            code, text = self.run_main(tmp, "libnet80211.a")
            self.assertEqual(code, 1)
            self.assertIn("LOADed as", text)
            self.assertIn("member ieee80211.o pulled", text)
            self.assertIn("links 1 section(s)", text)
            # libphy: only LOADed (a stand-in with no members still counts as on the link line).
            code, text = self.run_main(tmp, "libphy.a")
            self.assertEqual(code, 1)
            self.assertNotIn("pulled", text)


FLASH = "wifi-abi/btdm-0123/libbtdm_app_flash.a"
STDIO = "esp-idf/esp_stdio/libesp_stdio.a(stdio_vfs.c.obj)"
# Two contributors to one merged .str1.4 block: ESP-IDF's stdio_vfs.c.obj is listed first with
# the whole merged size, the retail lld_sync.o after it with size 0 (ld's usual map layout).
MERGED_MAP = f"""Archive member included to satisfy reference by file (symbol)

{FLASH}(lld_sync.o)
                              esp-idf/main/libmain.a(r_lld_sync_evt_canceled_cbk.c.obj) (w59_lld_sync_LC0)
esp-idf/esp_stdio/libesp_stdio.a(stdio_vfs.c.obj)
                              (esp_vfs_include_console_register)

Discarded input sections

 .text.unused   0x00000000       0x10 {FLASH}(lld_sync.o)

Memory Configuration

Linker script and memory map

LOAD esp-idf/main/libmain.a
LOAD {FLASH}

.flash.rodata   0x3c080000     0xb400
 .rodata.esp_stdio_register.str1.4
                0x3c080150     0xb307 {STDIO}
                                 0x51 (size before relaxing)
                0x3c0859ec                w59_lld_sync_LC0
 .rodata.lld_sync.str1.4
                0x3c08b457        0x0 {FLASH}(lld_sync.o)
                                 0x6c (size before relaxing)

Cross Reference Table
"""


class MergedStrings(unittest.TestCase):
    """Ruling #866: retail strings merged into an SHF_MERGE block are attributed to their own
    archive by symbol, never to the block's first contributor, and the checks fail on them."""

    def test_pure_core_reports_only_linked_symbols(self):
        pulled = {("libbtdm_app_flash.a", "lld_sync.o"): {"w59_lld_sync_LC0": 11, "w59_lld_sync_LC1": 20}}
        self.assertEqual(blob["merged_retail"](pulled, {"w59_lld_sync_LC0", "main"}),
                         [("libbtdm_app_flash.a", "lld_sync.o", "w59_lld_sync_LC0", 11)])
        # Negative: the member is pulled but the ELF defines none of its string symbols.
        self.assertEqual(blob["merged_retail"](pulled, {"main"}), [])

    def test_map_sizes_of_merge_sections_are_not_counted(self):
        totals, _, members = scan(MERGED_MAP)
        self.assertNotIn("libesp_stdio.a", totals)           # not retail anyway
        self.assertEqual(totals.get("libbtdm_app_flash.a", {}).get("rodata", 0), 0)
        self.assertEqual(blob["pulled_members"](MERGED_MAP), [(FLASH, "lld_sync.o")])

    def test_string_size_includes_the_nul(self):
        self.assertEqual(blob["string_size"](b"xx" + b"lld_sync.c\0zz", 2), 11)

    def run_main(self, merged, *flags):
        import contextlib, io, sys, tempfile
        main = blob["main"]
        g = main.__globals__
        saved = (g["find_merged_retail"], g["shutil"], sys.argv)

        class Which:
            @staticmethod
            def which(_):
                return "/usr/bin/true"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "c3_diagnostic.map").write_text(MERGED_MAP)
            (Path(tmp) / "c3_diagnostic.elf").write_bytes(b"\x7fELF")
            g["find_merged_retail"] = lambda build, map_text, elf: merged
            g["shutil"] = Which
            sys.argv = ["blob_bytes.py", tmp, *flags]
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    code = main()
            finally:
                g["find_merged_retail"], g["shutil"], sys.argv = saved
        return code, out.getvalue()

    LINKED = [("libbtdm_app_flash.a", "lld_sync.o", "w59_lld_sync_LC0", 11)]

    def test_require_out_and_no_code_fail_on_a_merged_retail_string(self):
        code, text = self.run_main(self.LINKED, "--require-out", "libbtdm_app_flash.a")
        self.assertEqual(code, 1)
        self.assertIn("merged string w59_lld_sync_LC0 (lld_sync.o) linked", text)
        self.assertIn("MERGED libbtdm_app_flash.a(lld_sync.o) w59_lld_sync_LC0 11", text)
        self.assertNotIn("libesp_stdio", text)
        code, text = self.run_main(self.LINKED, "--require-no-code")
        self.assertEqual(code, 1)
        self.assertIn("1 retail merged string(s) linked", text)

    def test_no_linked_string_passes_no_code(self):
        code, text = self.run_main([], "--require-no-code")
        self.assertEqual(code, 0, text)
        self.assertIn("retail merged strings linked: 0", text)

    def test_fails_closed_without_the_elf(self):
        import contextlib, io, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "c3_diagnostic.map").write_text(MERGED_MAP)
            saved = sys.argv
            sys.argv = ["blob_bytes.py", tmp]
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    code = blob["main"]()
            finally:
                sys.argv = saved
        self.assertEqual(code, 2)
        self.assertIn("merged-string check unavailable", out.getvalue())


if __name__ == "__main__":
    unittest.main()
