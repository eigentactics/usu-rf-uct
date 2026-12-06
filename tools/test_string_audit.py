# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""string_audit: per-body string references, compared by content with retail."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
import unittest

try:
    import string_audit as audit
except ImportError:  # pyelftools missing: the IDF python environment has it
    audit = None

HAVE_TOOLS = audit is not None and shutil.which("riscv32-esp-elf-gcc")


def compile_c(source, flags=()):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "t.c"
        src.write_text(textwrap.dedent(source))
        out = Path(tmp) / "t.o"
        subprocess.run(["riscv32-esp-elf-gcc", *audit.CFLAGS, *flags, "-c", str(src), "-o", str(out)],
                       check=True, capture_output=True)
        return audit.Obj(out.read_bytes())


def strings_of(obj, name):
    body = audit.c_body(obj, [name])
    found, calls, data, pool = audit.body_strings(obj, *body[:3])
    return found, calls, data, pool


def audit_pair(retail_src, c_src, name="f"):
    """compare() on one function compiled from two sources, the first standing in for retail."""
    robj, cobj = compile_c(retail_src), compile_c(c_src)
    r, r_calls, r_data, r_pool = strings_of(robj, name)
    c, c_calls, c_data, c_pool = strings_of(cobj, name)
    return audit.compare(c, r, audit.callee_strings(cobj, c_calls), audit.callee_strings(robj, r_calls),
                         c_data, r_data, c_pool, r_pool)


LOG = "extern void log_write(int, const char *, const char *, ...);\n"


@unittest.skipUnless(HAVE_TOOLS, "needs riscv32-esp-elf-gcc and pyelftools")
class StringAuditTest(unittest.TestCase):
    def test_context_space_is_a_mismatch(self):
        # The esp_mesh_txupQ_pending bug: a prefix macro ending in a space.
        retail = LOG + 'void f(int x) { if (x) log_write(2, "mesh", "W %s,%d[XON]not increase\\n", "f", x); }'
        c = LOG + '#define CTX "%s,%d "\nvoid f(int x) { if (x) log_write(2, "mesh", "W " CTX "[XON]not increase\\n", "f", x); }'
        c_only, r_only, moved, pooled = audit_pair(retail, c)
        self.assertEqual(c_only, ["W %s,%d [XON]not increase\n"])
        self.assertEqual(r_only, ["W %s,%d[XON]not increase\n"])

    def test_empty_placeholder_format_is_a_mismatch(self):
        # The mesh_xon_process_expired bug: "" where retail logs "... null args".
        retail = LOG + 'void f(int x) { if (!x) log_write(3, "mesh", "I (%d) %s: %s %u null args\\n", 0, "mesh", "f", 7); }'
        c = LOG + 'void f(int x) { if (!x) log_write(3, "mesh", "", 0, "mesh", "f", 7); }'
        c_only, r_only, _, _ = audit_pair(retail, c)
        self.assertEqual(c_only, [""])
        self.assertEqual(r_only, ["I (%d) %s: %s %u null args\n"])

    def test_same_text_in_another_section_matches(self):
        # Retail .rodata.str1.4 literal vs a C static const array: same bytes passed.
        retail = LOG + 'void f(void) { log_write(1, "mesh", "E (%d) %s: pandora\\n", 0, "mesh"); }'
        c = LOG + ('static const char fmt[] = "E (%d) %s: pandora\\n";\nstatic const char tag[] = "mesh";\n'
                   'void f(void) { log_write(1, tag, fmt, 0, tag); }')
        self.assertEqual(audit_pair(retail, c), ([], [], [], []))

    def test_string_pool_satisfies_but_cannot_hide_a_misspelling(self):
        retail = ('const char *f(int r) { switch (r) { case 1: return "too many"; case 2: return "cyclic";'
                  ' case 3: return "idle"; default: return ""; } }')
        good = ('static const char pool[] = "too many\\0\\0\\0\\0cyclic\\0\\0idle\\0\\0\\0\\0";\n'
                'const char *f(int r) { unsigned o = r == 1 ? 0 : r == 2 ? 12 : r == 3 ? 20 : 8;'
                ' return pool + o; }')
        c_only, r_only, moved, pooled = audit_pair(retail, good)
        self.assertEqual((c_only, r_only), ([], []))
        self.assertTrue(pooled)
        bad = good.replace("cyclic", "cycle\\0")
        c_only, r_only, _, _ = audit_pair(retail, bad)
        self.assertEqual(r_only, ["cyclic"])

    def test_pointer_table_is_followed(self):
        retail = 'const char *f(unsigned i) { switch (i) { case 0: return "STA_START"; case 1: return "STA_STOP"; } return "?"; }'
        c = ('static const char *const names[] = { "STA_START", "STA_STOP" };\n'
             'const char *f(unsigned i) { return i < 2 ? names[i] : "?"; }')
        self.assertEqual(audit_pair(retail, c)[:2], ([], []))
        c_bad = c.replace('"STA_STOP"', '"STA_STOPPED"')
        c_only, r_only, _, _ = audit_pair(retail, c_bad)
        self.assertEqual((c_only, r_only), (["STA_STOPPED"], ["STA_STOP"]))

    def test_jump_table_and_float_constant_are_not_strings(self):
        obj = compile_c("""
            extern float g; extern int h(int);
            int f(int x) {
                g = g * 0.9f;
                switch (x) { case 0: return h(1); case 1: return h(7); case 2: return h(9);
                             case 3: return h(3); case 4: return h(12); case 5: return h(2); }
                return 0;
            }""")
        found, _, data, _ = strings_of(obj, "f")
        self.assertEqual(found, {})
        self.assertIn(audit.data_key(bytes.fromhex("6666663f")), data)

    def test_string_section_bytes_match_plain_object_bytes(self):
        # Retail keeps the broadcast MAC as a merged "string"; wapi_set_key's C keeps an object.
        retail = 'extern int m(const void *, const void *, unsigned);\nint f(const void *a) { return m(a, "\\xff\\xff\\xff\\xff\\xff\\xff", 6); }'
        c = ('extern int m(const void *, const void *, unsigned);\n'
             'static const unsigned char bcast[7] = {255, 255, 255, 255, 255, 255, 0};\n'
             'int f(const void *a) { return m(a, bcast, 6); }')
        self.assertEqual(audit_pair(retail, c)[:2], ([], []))

    def test_static_helper_strings_count_as_moved_not_matched_blindly(self):
        retail = LOG + 'void f(int x) { if (x) log_write(1, "ESPNOW", "E (%d) %s: bad\\n", 0, "ESPNOW"); }'
        c = LOG + ('static void __attribute__((noinline)) bad(void) { log_write(1, "ESPNOW", "E (%d) %s: bad\\n", 0, "ESPNOW"); }\n'
                   'void f(int x) { if (x) bad(); }')
        c_only, r_only, moved, _ = audit_pair(retail, c)
        self.assertEqual((c_only, r_only), ([], []))
        self.assertEqual({m["string"] for m in moved}, {"ESPNOW", "E (%d) %s: bad\n"})


    def test_global_object_reached_by_anchor_or_by_name(self):
        # Retail esp_smartconfig_get_version returns SC_VERSION through a section anchor;
        # the C returns the extern SC_VERSION, defined by the retained retail data.
        robj = compile_c('const char SC_VERSION[] = "V3.0.3";\nconst char *f(void) { return SC_VERSION; }')
        cobj = compile_c('extern const char SC_VERSION[];\nconst char *f(void) { return SC_VERSION; }')
        r_ext, r_glob = audit.named_objects(robj, *audit.c_body(robj, ["f"])[:3])
        c_ext, c_glob = audit.named_objects(cobj, *audit.c_body(cobj, ["f"])[:3])
        self.assertEqual(r_glob, {"V3.0.3": "SC_VERSION"})
        self.assertEqual(c_ext, {"SC_VERSION"})

    def test_dram_str_literal_matches_a_rodata_literal(self):
        # libcoexist passes DRAM_STR() formats: a const array in its own writable .dram1.<n>.
        retail = LOG + ('static char __attribute__((section(".dram1.7"))) fmt[] = "[%u] CO: init coex schm error!\\n";\n'
                        'void f(int x) { if (x) log_write(1, "", fmt, x); }')
        c = LOG + 'void f(int x) { if (x) log_write(1, "", "[%u] CO: init coex schm error!\\n", x); }'
        self.assertEqual(audit_pair(retail, c)[:2], ([], []))
        c_bad = c.replace("schm ", "")
        self.assertEqual(audit_pair(retail, c_bad)[:2], (["[%u] CO: init coex error!\n"],
                                                         ["[%u] CO: init coex schm error!\n"]))

    def test_dram_section_stored_to_is_not_a_literal(self):
        retail = LOG + ('static char __attribute__((section(".dram1.7"))) fmt[] = "abc";\n'
                        'void f(int x) { fmt[0] = x; log_write(1, "", fmt, x); }')
        found, _, _, _ = strings_of(compile_c(retail), "f")
        self.assertNotIn("abc", found)

    def test_zeroed_dram_variable_is_not_an_empty_string(self):
        found, _, _, _ = strings_of(compile_c(
            'static unsigned __attribute__((section(".dram1.3"))) v[2];\n'
            'unsigned f(unsigned i) { return v[i]; }'), "f")
        self.assertEqual(found, {})

    def test_byte_table_is_not_a_string(self):
        # freq_get_i2c_data's register rows {99, 0, 15, 15} read as "c" up to the zero.
        obj = compile_c('static const unsigned char rows[8] = {99, 0, 15, 15, 98, 1, 16, 16};\n'
                        'unsigned f(unsigned i) { return rows[i] + rows[i + 1]; }')
        found, _, data, _ = strings_of(obj, "f")
        self.assertEqual(found, {})
        self.assertTrue(data)

    def test_bytes_without_nul_match_for_a_constant_length_mem_call(self):
        # wifi_create_sta: retail memcpy(dst, "\xff"*6, 6) from a merged string; the C keeps
        # a 6-byte object. Neither side reads the NUL, so the bytes passed are the same.
        retail = ('extern void *memcpy(void *, const void *, unsigned);\n'
                  'void f(unsigned char *d) { memcpy(d + 4, "\\xff\\xff\\xff\\xff\\xff\\xff", 6); }')
        c = ('extern void *memcpy(void *, const void *, unsigned);\n'
             'static const unsigned char bcast[6] = {255, 255, 255, 255, 255, 255};\n'
             'void f(unsigned char *d) { memcpy(d + 4, bcast, 6); }')
        self.assertEqual(audit_row(retail, c)[:2], ([], []))
        # Reading seven bytes would include retail's NUL and the byte past the C object.
        self.assertEqual(audit_row(retail.replace(", 6)", ", 7)"), c.replace(", 6)", ", 7)"))[1],
                         ["<data ffffffffffff00>"])
        # Different bytes never match.
        self.assertEqual(audit_row(retail, c.replace("255, 255}", "255, 254}"))[1], ["<data ffffffffffff00>"])

    def test_li_a2_decoding(self):
        self.assertEqual(audit._li_a2(0x4619, 2), 6)       # c.li a2,6
        self.assertEqual(audit._li_a2(0x00700613, 4), 7)   # addi a2,zero,7
        self.assertIsNone(audit._li_a2(0x4599, 2))         # c.li a1,6
        self.assertFalse(audit._a2_may_write(0x0511, 2))  # c.addi a0,4
        self.assertTrue(audit._a2_may_write(0x862a, 2))   # c.mv a2,a0
        self.assertIsNone(audit._a2_may_write(0x9782, 2))  # c.jalr a5

    def test_renamed_retail_label_reads_the_retail_literal(self):
        # libbtdm_app_flash copies pass retail's own .LC0 through the removal build's
        # global alias (w59_<member>_LC0); a weak symbol nobody defines is NULL instead.
        robj = compile_c('extern void a(int, const char *, int);\nvoid f(void) { a(0, "llm.c", 9); }')
        cobj = compile_c('extern void a(int, const char *, int);\nextern const char lc0[] __asm__("w59_m_LC0");\n'
                         'void f(void) { a(0, lc0, 9); }')
        class One:
            def member(self, _):
                return robj
        saved = dict(audit._ALIASES)
        audit._ALIASES.clear()
        audit._ALIASES.update({"w59_m_LC0": ("m.o", ".LC0"), "": ("", "")})
        try:
            found, pool = audit.alias_strings(cobj, *audit.c_body(cobj, ["f"])[:3], One())
        finally:
            audit._ALIASES.clear()
            audit._ALIASES.update(saved)
        self.assertEqual(found, {"llm.c": "retail-alias:w59_m_LC0"})
        weak = compile_c('extern void a(int, const char *, int);\n'
                         'extern const char lc0[] __attribute__((weak));\nvoid f(void) { a(0, lc0, 9); }')
        self.assertEqual(audit.alias_strings(weak, *audit.c_body(weak, ["f"])[:3], One()), ({}, set()))

    def test_the_removal_build_alias_table_is_read(self):
        aliases = audit.retail_aliases()
        self.assertEqual(aliases.get("w59_rf_txpwr_LC0"), ("rf_txpwr.o", ".LC0"))


def audit_row(retail_src, c_src, name="f"):
    """audit_entry's whole comparison (compare + the post-passes) on two compiled sources."""
    robj, cobj = compile_c(retail_src), compile_c(c_src)
    with tempfile.TemporaryDirectory() as tmp:
        class One:
            def member(self, _):
                return robj
        rbody = audit.c_body(robj, [name])
        entry = {"member": "m.o", "section": robj.section(rbody[0]).name, "offset": 0, "archive": "libpp.a"}
        src = Path(tmp) / "f.c"
        src.write_text(textwrap.dedent(c_src))
        orig = audit.source_for, audit.compile_source
        audit.source_for = lambda key, entry: src
        audit.compile_source = lambda *a, **k: cobj_bytes
        try:
            with open(src.with_suffix(".o"), "wb"):
                pass
            subprocess.run(["riscv32-esp-elf-gcc", *audit.CFLAGS, "-c", str(src), "-o", str(src.with_suffix(".o"))],
                           check=True, capture_output=True)
            cobj_bytes = src.with_suffix(".o").read_bytes()
            row = audit.audit_entry(name, entry, One(), Path(tmp) / "w")
        finally:
            audit.source_for, audit.compile_source = orig
    return row.get("c_only", []), row.get("retail_only", []), row


@unittest.skipUnless(audit is not None, "needs pyelftools")
class LedgerTest(unittest.TestCase):
    def test_c_names_prefer_the_source_stem(self):
        entry = {"section": ".text.send_msg_with_none"}
        names = audit.c_names("ble_mesh_lc::send_msg_with_none@rpr_cli.c.o", entry,
                              Path("targets/esp32c3/baseline/main/ble_mesh_helpers/w60_rpr_cli_send_msg_with_none.c"))
        self.assertEqual(names[:2], ["w60_rpr_cli_send_msg_with_none", "send_msg_with_none"])

    def test_every_lane_d_archive_is_pinned(self):
        paths = audit.archive_paths()
        for archive in audit.LANE_D:
            self.assertIn(archive, paths)

    def test_every_claude_archive_is_pinned(self):
        paths = audit.archive_paths()
        for archive in audit.CLAUDE:
            self.assertIn(archive, paths)

    def test_ledger_spellings_map_to_one_archive(self):
        net = "ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"
        self.assertEqual(audit.entry_archive({"member": "ieee80211_scan.o"}), "libnet80211.a")
        self.assertEqual(audit.entry_archive({"archive_sha256": net}), "libnet80211.a")
        for spelling, name in (("components/esp_phy/lib/esp32c3/libbttestmode.a", "libbttestmode.a"),
                               ("components/esp_phy/lib/esp32c3/librftest.a", "librftest.a"),
                               ("components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a", "libbtdm_app.a"),
                               ("libbtdm_app.a", "libbtdm_app.a"), ("libbtdm_app_flash.a", "libbtdm_app_flash.a"),
                               ("log_compressed/libble_mesh.a", "log_compressed/libble_mesh.a")):
            self.assertEqual(audit.entry_archive({"archive": spelling}), name)
        ledger = __import__("json").loads(audit.LEDGER.read_text())
        both = {e["archive"] for _, e in audit.selected_entries(ledger, ["libbtdm_app.a"])}
        self.assertEqual(both, {"libbtdm_app.a", "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"})

    @unittest.skipUnless(HAVE_TOOLS, "needs riscv32-esp-elf-gcc")
    def test_verifier_compile_flags(self):
        # verify_btdm_flash.py: candidate.c, -DCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1, -I rate_helpers;
        # the Wi-Fi fixture verifiers copy to candidate.c; verify.py compiles in place.
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "probe.c"
            src.write_text('#include "btdm/variant.h"\n'
                           '#ifdef CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY\nconst char *f(void) { return "flash " __FILE__; }\n'
                           '#else\nconst char *f(void) { return "iram " __FILE__; }\n#endif\n')
            def text(verifier, archive="libbtdm_app_flash.a"):
                obj = audit.Obj(audit.compile_source(src, archive, Path(tmp) / (verifier or "none"), verifier))
                return set(audit.body_strings(obj, *audit.c_body(obj, ["f"])[:3])[0])
            self.assertEqual(text("btdm-flash"), {"flash candidate.c"})
            with self.assertRaisesRegex(RuntimeError, "variant.h"):  # no -I rate_helpers there
                text("parallel-rate", "libnet80211.a")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "probe.c"
            src.write_text('const char *f(void) { return __FILE__; }\n')
            for verifier, expect in (("rv32-capacity", str(src.resolve())), ("leaf-campaign", "candidate.c")):
                obj = audit.Obj(audit.compile_source(src, "libnet80211.a", Path(tmp) / verifier, verifier))
                self.assertEqual(set(audit.body_strings(obj, *audit.c_body(obj, ["f"])[:3])[0]), {expect})


# One known-good body per Claude archive (and both libbtdm_app spellings), plus the bodies
# string-audit-claude fixed. Each must compile with its verifier's flags and match retail.
KNOWN_GOOD = {
    "libnet80211.a": ["cnx_obss_scan", "wifi_create_sta"],
    "libpp.a": ["pm_set_sleep_type"],
    "libphy.a": ["pbus_print", "freq_get_i2c_data"],
    "libcoexist.a": ["coex_wifi_channel_get", "coex_core_pre_init"],
    "libcore.a": ["misc_nvs_load"],
    "libbtbb.a": ["coex_pti_print"],
    "librftest.a": ["module_test_func_local", "run_rftest_case"],
    "libbttestmode.a": ["rw_le_pq_testmode_rxevt"],
    "libbtdm_app.a": ["btdm_osi_funcs_register", "f_hci_le_set_ext_adv_en_cmd_handler", "r_nvds_init",
                      "r_lld_res_list_add"],
    # bt_controller_txpwr_index_2_level reaches "rf_txpwr.c" through w59_rf_txpwr_LC0;
    # r_ke_event_callback_set used a weak (NULL) file symbol before Bug #80.
    "libbtdm_app_flash.a": ["btdm_flash::btdm_osi_funcs_register", "btdm_flash::btdm_rom_ref_init",
                            "btdm_flash::bt_controller_txpwr_index_2_level",
                            "btdm_flash::r_ke_event_callback_set"],
}


@unittest.skipUnless(HAVE_TOOLS and audit is not None and all(
    p.is_file() for p, _ in (audit.archive_paths().get(a, (Path("/nonexistent"), None)) for a in KNOWN_GOOD)),
    "needs the pinned ESP-IDF archives and riscv32-esp-elf-gcc")
class ClaudeArchivesTest(unittest.TestCase):
    def test_known_good_bodies_match(self):
        keys = {k for ks in KNOWN_GOOD.values() for k in ks}
        report = audit.run(list(KNOWN_GOOD), keys, jobs=4)
        for archive, names in KNOWN_GOOD.items():
            data = report["archives"][archive]
            # A bare name also selects the other libbtdm build's key of the same body.
            self.assertGreaterEqual(data["bodies"], len(names), archive)
            self.assertEqual([r for r in data["rows"] if r["status"] not in audit.NORMALISED], [], archive)


if __name__ == "__main__":
    unittest.main()
