# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ptr_content_audit: C-defined data objects compared, bytes and relocations, with retail."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
import unittest

try:
    import ptr_content_audit as audit
except ImportError:  # pyelftools missing: the IDF python environment has it
    audit = None

HAVE_TOOLS = audit is not None and shutil.which("riscv32-esp-elf-gcc")


def compile_c(source, flags=()):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "t.c"
        src.write_text(textwrap.dedent(source))
        out = Path(tmp) / "t.o"
        subprocess.run(["riscv32-esp-elf-gcc", *audit.sa.CFLAGS, *flags, "-c", str(src), "-o", str(out)],
                       check=True, capture_output=True)
        return audit.prepare(audit.sa.Obj(out.read_bytes()))


def refs(obj, name):
    body = audit.sa.c_body(obj, [name])
    return audit.body_refs(obj, *body[:3])


def pair(retail_src, c_src, name="get", retail_flags=(), c_flags=()):
    """pair_and_compare() on one function compiled twice, the first standing in for retail."""
    robj, cobj = compile_c(retail_src, retail_flags), compile_c(c_src, c_flags)
    c_objs, _, _ = refs(cobj, name)
    r_refs, _, r_jumps = refs(robj, name)
    return c_objs, audit.pair_and_compare(c_objs, robj, None, r_refs, r_jumps)


HANDLERS = "".join(f"extern void h{i}(void);\n" for i in range(3))
# Bug #57's shape: {opcode, handler} pairs, returned by address.
RETAIL_TAB = HANDLERS + """
struct ent { unsigned short op; unsigned short pad; void (*fn)(void); };
static const struct ent tab[3] = { {0x0406, 0, h0}, {0x041d, 0, h1}, {0x0c7b, 0, h2} };
const void *get(void) { return tab; }
"""


def issues_of(results):
    return [i for _, _, _, issues in results for i in issues]


@unittest.skipUnless(HAVE_TOOLS, "needs riscv32-esp-elf-gcc and pyelftools")
class PtrContentAuditTest(unittest.TestCase):
    def test_bug57_raw_image_without_relocations(self):
        # The r_llc_hci_cmd_handler_tab_p_get bug: the section's bytes, none of its relocations.
        c = """
        static const unsigned char tab[24] __attribute__((aligned(4))) = {
            0x06, 0x04, 0, 0, 0, 0, 0, 0, 0x1d, 0x04, 0, 0, 0, 0, 0, 0, 0x7b, 0x0c, 0, 0, 0, 0, 0, 0 };
        const void *get(void) { return tab; }
        """
        c_objs, results = pair(RETAIL_TAB, c)
        self.assertEqual(results[0][2], "name")
        missing = [i for i in issues_of(results) if i["issue"] == "slot-missing"]
        self.assertEqual([(i["offset"], i["side"], i["target"][2]) for i in missing],
                         [(4, "retail-only", "h0"), (12, "retail-only", "h1"), (20, "retail-only", "h2")])
        loc, uses = next(iter(c_objs.values()))
        self.assertIn("addr_a0", uses)  # the getter returns the table's address

    def test_same_table_matches(self):
        _, results = pair(RETAIL_TAB, RETAIL_TAB)
        self.assertEqual(issues_of(results), [])

    def test_swapped_handler_is_a_slot_target_issue(self):
        c = RETAIL_TAB.replace("{0x041d, 0, h1}, {0x0c7b, 0, h2}", "{0x041d, 0, h2}, {0x0c7b, 0, h1}")
        _, results = pair(RETAIL_TAB, c)
        targets = [(i["offset"], i["c"][2], i["retail"][2]) for i in issues_of(results)
                   if i["issue"] == "slot-target"]
        self.assertEqual(targets, [(12, "h2", "h1"), (20, "h1", "h2")])

    def test_byte_difference(self):
        c = RETAIL_TAB.replace("0x0c7b", "0x0c7c")
        _, results = pair(RETAIL_TAB, c)
        spans = [i for i in issues_of(results) if i["issue"] == "bytes"]
        self.assertEqual(spans[0]["spans"], [dict(offset=16, c="7c", retail="7b")])

    def test_writable_copy_of_const_table_is_a_kind_issue(self):
        c = RETAIL_TAB.replace("static const struct ent tab", "static struct ent tab")
        _, results = pair(RETAIL_TAB, c)
        self.assertEqual([i["issue"] for i in issues_of(results)], ["kind"])

    def test_nested_table_is_compared_through_its_slot(self):
        retail = """
        static const unsigned char inner[4] = {1, 2, 3, 4};
        static const struct { int n; const unsigned char *p; } outer = {4, inner};
        const void *get(void) { return &outer; }
        """
        c = retail.replace("{1, 2, 3, 4}", "{1, 2, 3, 5}")
        _, results = pair(retail, c)
        found = issues_of(results)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["issue"], "bytes")
        self.assertIn("via slot", found[0]["object"])

    def test_positional_pairing_and_missing_string_slot(self):
        # nwk_event_id2str's shape: a C names table with a NULL hole where retail's
        # switch-converted CSWTCH table holds the default string.
        retail = """
        const char *get(unsigned id) {
            switch (id) { case 0: return "a"; case 1: return "b"; case 3: return "d";
                          case 4: return "e"; case 5: return "f"; default: return "MAX"; }
        }
        """
        c = """
        const char *get(unsigned id) {
            static const char *const names[6] = {"a", "b", 0, "d", "e", "f"};
            return id <= 5u ? names[id] : "MAX";
        }
        """
        _, results = pair(retail, c)
        self.assertEqual(results[0][2], "position")
        missing = [i for i in issues_of(results) if i["issue"] == "slot-missing"]
        self.assertEqual([(i["offset"], bytes.fromhex(i["target"][2])) for i in missing], [(8, b"MAX")])

    def test_switch_arms_against_string_table(self):
        # wifi_event_id2str's shape: retail's switch is a jump table whose arms return
        # strings; the C indexes a string table and takes the shared fallback for NULL.
        arms = "".join(f'case {i}: return "s{i}";' for i in range(9) if i != 4)
        retail = 'extern const char *other(unsigned);\nconst char *get(unsigned id) { switch (id) {' \
                 + arms + ' default: return other(id); } }'
        names = ", ".join("0" if i == 4 else f'"s{i}"' for i in range(9))
        c = ('extern const char *other(unsigned);\nconst char *get(unsigned id) {\n'
             f'static const char *const names[9] = {{{names}}};\n'
             'if (id < 9u && names[id]) return names[id];\nreturn other(id); }')
        flags = ("-fno-tree-switch-conversion",)
        robj = compile_c(retail, flags)
        self.assertTrue(refs(robj, "get")[2], "retail stand-in should compile to a jump table")
        _, results = pair(retail, c, retail_flags=flags)
        self.assertEqual(results[0][2], "switch")
        self.assertEqual(issues_of(results), [])
        _, results = pair(retail, c.replace('"s7"', '"s8"'), retail_flags=flags)
        self.assertEqual([(i["issue"], i["index"], i["c"], i["retail"]) for i in issues_of(results)],
                         [("switch-arm", 7, "s8", "s7")])

    def test_jump_tables_and_strings_are_not_objects(self):
        src = "extern int g(int);\nint get(int x) { switch (x) {" + "".join(
            f"case {i}: return g({i * 7});" for i in range(10)) + ' default: return g((int)"str"); } }'
        objs, _, jumps = refs(compile_c(src, ("-fno-tree-switch-conversion",)), "get")
        self.assertEqual(objs, {})
        self.assertEqual(len(jumps), 1)

    def test_static_helper_objects_are_reached(self):
        src = """
        static const int tab[3] = {7, 8, 9};
        static __attribute__((noinline)) const int *helper(void) { return tab; }
        const int *get(void) { return helper(); }
        """
        objs, _, _ = refs(compile_c(src), "get")
        self.assertEqual([loc.label() for loc, _ in objs.values()], ["tab"])


@unittest.skipUnless(audit is not None, "needs pyelftools")
class LedgerSourcesTest(unittest.TestCase):
    def test_extra_sources_from_seqdiff_members(self):
        found = audit.extra_sources({"libnet80211.a"})
        self.assertIn("targets/esp32c3/baseline/main/rate_helpers/ieee80211_sta_data.c", found["libnet80211.a"])
        self.assertEqual(audit.extra_sources({"libwapi.a"}), {})

    def test_ledger_archive_names(self):
        ledger = {"archive": {"name": "libnet80211.a"}}
        self.assertEqual(audit.ledger_archive({}, ledger), "libnet80211.a")
        self.assertEqual(audit.ledger_archive({"archive": "components/bt/esp_ble_mesh/lib/lib/esp32c3/"
                                                          "log_compressed/libble_mesh.a"}, ledger),
                         "log_compressed/libble_mesh.a")
        self.assertEqual(audit.ledger_archive({"archive": "components/bt/controller/lib_esp32c3_family/"
                                                          "esp32c3/libbtdm_app.a"}, ledger), "libbtdm_app.a")


if __name__ == "__main__":
    unittest.main()
