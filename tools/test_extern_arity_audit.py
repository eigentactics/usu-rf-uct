# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""extern_arity_audit: helper-directory scope, link configurations and IDF callees."""
from pathlib import Path
import tempfile
import textwrap
import unittest

import extern_arity_audit as audit

# targets/esp32c3/baseline/main/ble_mesh_helpers/forwarding_table_add.c before ff5931e1 (excerpt): the
# prototype drops the mutex pointer that ext.c's definition passes on.
PRE_FF5931E1 = """\
#include <stddef.h>
extern void *bt_mesh_ext_calloc(size_t size);
extern void *bt_mesh_ext_mutex_create(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);

void forwarding_table_add(void *model, void *ctx, void *buf)
{
    void *entry = bt_mesh_ext_calloc(48);
    if (entry == NULL) {
        return;
    }
    bt_mesh_ext_mutex_create();
    bt_mesh_ext_r_mutex_lock(entry);
}
"""
EXT_C = """\
#include <stdint.h>

/* Mutex
 * (a multi-line comment keeps the line numbers below honest)
 */
void bt_mesh_ext_mutex_create(void *mutex)
{
    bt_mesh_mutex_create(mutex);
}

void bt_mesh_ext_r_mutex_lock(void *mutex)
{
    bt_mesh_r_mutex_lock(mutex);
}

void *bt_mesh_ext_calloc(size_t size)
{
    return bt_mesh_calloc(size);
}
"""


class AuditTree:
    def __init__(self, files):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text))

    def run(self, idf=True, catalog=None):
        findings, _ = audit.audit(helpers=self.root / "main", idf=self.root / "idf" if idf else None,
                                  catalog=catalog or {}, root=self.root)
        return [(f["file"], f["callee"], f["source"], f["declared"], f["definition"]) for f in findings], findings

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.tmp.cleanup()


class IdfCalleeTest(unittest.TestCase):
    def test_pre_ff5931e1_forwarding_table_add_is_flagged_from_ext_c(self):
        with AuditTree({"main/ble_mesh_helpers/forwarding_table_add.c": PRE_FF5931E1,
                        "idf/components/bt/esp_ble_mesh/lib/ext.c": EXT_C}) as tree:
            rows, findings = tree.run()
            self.assertEqual(rows, [("main/ble_mesh_helpers/forwarding_table_add.c", "bt_mesh_ext_mutex_create",
                                     "idf", 0, 1)])
            self.assertEqual(findings[0]["definition_file"], "components/bt/esp_ble_mesh/lib/ext.c:6")
            self.assertEqual(findings[0]["unpassed_used"], [0])

    def test_the_fixed_prototype_is_clean(self):
        fixed = PRE_FF5931E1.replace("extern void *bt_mesh_ext_mutex_create(void);",
                                     "extern void bt_mesh_ext_mutex_create(void *mutex);")
        fixed = fixed.replace("bt_mesh_ext_mutex_create();", "bt_mesh_ext_mutex_create(entry);")
        with AuditTree({"main/ble_mesh_helpers/forwarding_table_add.c": fixed,
                        "idf/components/bt/esp_ble_mesh/lib/ext.c": EXT_C}) as tree:
            self.assertEqual(tree.run()[0], [])

    def test_without_idf_the_callee_is_unknown(self):
        with AuditTree({"main/ble_mesh_helpers/forwarding_table_add.c": PRE_FF5931E1,
                        "idf/components/bt/esp_ble_mesh/lib/ext.c": EXT_C}) as tree:
            self.assertEqual(tree.run(idf=False)[0], [])

    def test_idf_only_flags_more_parameters_and_skips_static_and_varargs(self):
        caller = """\
            extern int esp_wide(int a, int b, int c);
            extern int esp_local(int a);
            extern int esp_print(const char *fmt);
            extern int esp_header_only(int a);
            void caller(void) { esp_wide(1, 2, 3); esp_local(1); esp_print("x"); esp_header_only(1); }
            """
        idf_src = """\
            int esp_wide(int a) { return a; }
            static int esp_local(int a, int b) { return a + b; }
            int esp_print(const char *fmt, ...) { return fmt != 0; }
            """
        header = "int esp_header_only(int a, int b);\n"
        with AuditTree({"main/rate_helpers/caller.c": caller, "idf/components/esp_wifi/src/x.c": idf_src,
                        "idf/components/esp_wifi/include/esp_x.h": header}) as tree:
            self.assertEqual(tree.run()[0], [("main/rate_helpers/caller.c", "esp_header_only", "idf", 1, 2)])

    def test_reconstruction_definition_wins_over_idf(self):
        with AuditTree({"main/rate_helpers/caller.c": "extern int g(int a);\nvoid caller(void) { g(1); }\n",
                        "main/rate_helpers/g.c": "int g(int a) { return a; }\n",
                        "idf/components/esp_phy/src/g.c": "int g(int a, int b) { return a + b; }\n"}) as tree:
            self.assertEqual(tree.run()[0], [])


class ScopeAndLinkTest(unittest.TestCase):
    def test_every_helpers_directory_is_scanned(self):
        with AuditTree({"main/ble_mesh_helpers/caller.c": "extern int g(int a);\nint caller(void) { return g(1); }\n",
                        "main/rate_helpers/g.c": "int g(int a, int b) { return a + b; }\n"}) as tree:
            self.assertEqual(tree.run()[0], [("main/ble_mesh_helpers/caller.c", "g", "reconstruction", 1, 2)])

    def test_flash_copy_is_compared_in_the_flash_build_only(self):
        files = {"main/rate_helpers/g.c": "int g(int a) { return a; }\n",
                 "main/btdm_flash_helpers/g.c": "int g(int a, int b) { return a + b; }\n",
                 # A flash caller links the flash copy of g.
                 "main/btdm_flash_helpers/fc.c": "extern int g(int a);\nint fc(void) { return g(1); }\n",
                 # A shared caller is in both builds, so it meets both copies.
                 "main/rate_helpers/shared.c": "extern int g(int a);\nint shared(void) { return g(1); }\n",
                 # rate_helpers/rc.c is replaced by btdm_flash_helpers/rc.c in the flash build.
                 "main/rate_helpers/rc.c": "extern int g(int a);\nint rc(void) { return g(1); }\n",
                 "main/btdm_flash_helpers/rc.c": "extern int g(int a, int b);\nint rc(void) { return g(1, 2); }\n"}
        with AuditTree(files) as tree:
            rows, findings = tree.run()
            self.assertEqual(sorted(rows), [("main/btdm_flash_helpers/fc.c", "g", "reconstruction", 1, 2),
                                            ("main/rate_helpers/shared.c", "g", "reconstruction", 1, 2)])
            shared = next(f for f in findings if f["file"].endswith("shared.c"))
            self.assertEqual((shared["definition_file"], shared["links"]),
                             ("main/btdm_flash_helpers/g.c", ["btdm_flash_helpers"]))

    def test_same_name_in_two_linked_directories_is_reported_ambiguous(self):
        with AuditTree({"main/rate_helpers/g.c": "int g(int a, int b) { return a + b; }\n",
                        "main/ble_mesh_helpers/g.c": "int g(int a, int b) { return a - b; }\n",
                        "main/rate_helpers/c.c": "extern int g(int a);\nint c(void) { return g(1); }\n"}) as tree:
            _, findings = tree.run()
            self.assertEqual(len(findings), 2)
            self.assertTrue(all(f["ambiguous"] for f in findings))


class RefinementsTest(unittest.TestCase):
    """The arity-triage-01 refinements still hold with the wider scope."""

    def test_uint64_register_pair(self):
        files = {"main/rate_helpers/pm_thr.c": "#include <stdint.h>\n"
                 "int pm_thr(uint64_t now, uint32_t thr) { return now > thr; }\n",
                 "main/rate_helpers/ok.c": "#include <stdint.h>\nextern int pm_thr(uint64_t now, uint32_t thr);\n"
                 "int ok(void) { return pm_thr(1, 2); }\n",
                 "main/rate_helpers/bad.c": "#include <stdint.h>\nextern int pm_thr(uint32_t now, uint32_t thr);\n"
                 "int bad(void) { return pm_thr(1, 2); }\n"}
        with AuditTree(files) as tree:
            rows, findings = tree.run()
            self.assertEqual(rows, [("main/rate_helpers/bad.c", "pm_thr", "reconstruction", 2, 3)])
            self.assertEqual(findings[0]["unpassed_used"], [2])

    def test_address_only_use_is_not_a_call(self):
        files = {"main/rate_helpers/cb.c": "int cb(int a, int b) { return a + b; }\n",
                 "main/rate_helpers/reg.c": "extern int cb(void);\nvoid *const table[] = { (void *)cb };\n"}
        with AuditTree(files) as tree:
            self.assertEqual(tree.run()[0], [])

    def test_forwarder_reads_only_what_its_target_reads(self):
        files = {"main/rate_helpers/fwd.c": "extern int tgt(int a, int b);\nint fwd(int a, int b) { return tgt(a, b); }\n",
                 "main/rate_helpers/tgt.c": "int tgt(int a, int b) { (void)b; return a; }\n",
                 "main/rate_helpers/c.c": "extern int fwd(int a);\nint c(void) { return fwd(1); }\n"}
        with AuditTree(files) as tree:
            self.assertEqual(tree.run()[0], [])
            (tree.root / "main/rate_helpers/tgt.c").write_text("int tgt(int a, int b) { return a + b; }\n")
            self.assertEqual(tree.run()[0], [("main/rate_helpers/c.c", "fwd", "reconstruction", 1, 2)])

    def test_unread_extra_parameter_is_not_flagged(self):
        files = {"main/rate_helpers/g.c": "int g(int a, int b) { (void)b; return a; }\n",
                 "main/rate_helpers/c.c": "extern int g(int a);\nint c(void) { return g(1); }\n"}
        with AuditTree(files) as tree:
            self.assertEqual(tree.run()[0], [])


if __name__ == "__main__":
    unittest.main()
