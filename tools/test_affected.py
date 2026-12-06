# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tests for affected.py, the body selection behind regress.py --since and merge.py's affected gate.

The module is loaded by path; oracle/rv32 never goes on sys.path (its queue.py
shadows the standard library)."""
import importlib.util
import json
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_spec = importlib.util.spec_from_file_location("c3_affected_under_test", HERE / "affected.py")
affected = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(affected)

RV = "oracle/rv32"
LEAF = "tools/leaf-campaign"
FILES = {
    "targets/esp32c3/baseline/main/rate_helpers/a.c": '#include "x.h"\nint a(void) { return X; }\n',
    "targets/esp32c3/baseline/main/rate_helpers/b.c": '#include <stdint.h>\nint b(void) { return 2; }\n',
    "targets/esp32c3/baseline/main/rate_helpers/c.c": '#if 0\n#include "sub/y.h"\n#endif\nint c(void) { return 3; }\n',
    "targets/esp32c3/baseline/main/rate_helpers/leaf.c": 'int leaf(void) { return 4; }\n',
    "targets/esp32c3/baseline/main/rate_helpers/x.h": '#include "sub/y.h"\n#define X Y\n',
    "targets/esp32c3/baseline/main/rate_helpers/sub/y.h": '#define Y 1\n',
    "targets/esp32c3/baseline/main/rate_helpers/other/y.h": '#define Y 2\n',
    "targets/esp32c3/baseline/main/rate_helpers/bf.c": 'int bf(void) { return 5; }\n',
    f"{RV}/verify.py": "import catalog\nimport targets\nimport wave7_callbacks\n",
    f"{RV}/targets.py": "import importlib\ndef fam(f):\n    return importlib.import_module(f\"case_families.{f}\")\n",
    f"{RV}/verify_btdm_flash.py": "import btdm_world\n",
    f"{RV}/btdm_world.py": "X = 1\n",
    f"{RV}/some_search_tool.py": "import catalog\n",
    f"{RV}/catalog.py": textwrap.dedent('''\
        TARGETS = {
            "a": ("a.o", "int", "void", "fa", ()),
            "b": ("b.o", "int", "void", "fb", ()),
            "c": ("c.o", "int", "void", "fc", ()),
        }

        MEMBER_ARCHIVE = {
            "a.o": ("libx.a", ()),
        }
        '''),
    f"{RV}/case_families/fa.py": "def cases(): return []\n",
    f"{RV}/case_families/fb.py": "from case_families import fa\n",
    f"{RV}/case_families/fc.py": "def cases(): return []\n",
    f"{RV}/case_families/shared.py": "X = 1\n",
    f"{RV}/wave7_callbacks.py": "CALLBACKS = []\n",
    f"{RV}/btdm_cases/b.json": "{}\n",
    f"{RV}/btdm_cases/zzz.json": "{}\n",
    f"{RV}/README.md": "docs\n",
    f"{LEAF}/verify.py": "\n",
    f"{LEAF}/support.S": "\n",
    "sdk/c3-radio-archives.sha256": "00 libx.a\n",
    "evidence/run-01/README.md": "evidence\n",
    "tools/lanes/merge.py": "\n",
    "ledger/esp32c3.json": json.dumps({"entries": {k: {"source": f"targets/esp32c3/baseline/main/rate_helpers/{k}.c"}
                                                          for k in ("a", "b", "c", "leaf", "bf")}}, indent=1),
}
JOBS = [dict(key=k, target=k, source=f"targets/esp32c3/baseline/main/rate_helpers/{k}.c", script=f"{RV}/verify.py") for k in "abc"]
JOBS.append(dict(key="leaf", target="leaf", source="targets/esp32c3/baseline/main/rate_helpers/leaf.c", script=f"{LEAF}/verify.py"))
JOBS.append(dict(key="bf", target="bf", source="targets/esp32c3/baseline/main/rate_helpers/bf.c", script=f"{RV}/verify_btdm_flash.py"))


def sh(root, *args):
    return subprocess.run(args, cwd=root, check=True, capture_output=True, text=True).stdout


class SyntheticTree(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for path, text in FILES.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text)
        (self.root / ".gitignore").write_text("local/\n")
        sh(self.root, "git", "init", "-q", "-b", "main")
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")
        self.base = sh(self.root, "git", "rev-parse", "HEAD").strip()

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, path, text=None, append="\n/* edit */\n", commit=True):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text if text is not None else p.read_text() + append)
        if commit:
            sh(self.root, "git", "add", "-A")
            sh(self.root, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "edit")

    def selected(self, worktree=True):
        base, changed = affected.changed_files(self.root, self.base, worktree=worktree)
        self.result = affected.select(self.root, base, changed, JOBS, worktree=worktree)
        return set(self.result["selected"])

    def test_committed_source_edit_is_selected(self):
        # regress.py --changed graded 0 bodies once the edit was committed (verifier-audit-01 G2).
        self.edit("targets/esp32c3/baseline/main/rate_helpers/b.c")
        self.assertEqual(self.selected(), {"b"})
        self.assertEqual(self.selected(worktree=False), {"b"})

    def test_uncommitted_edit_is_selected_in_worktree_mode_only(self):
        self.edit("targets/esp32c3/baseline/main/rate_helpers/b.c", commit=False)
        self.assertEqual(self.selected(), {"b"})
        self.assertEqual(self.selected(worktree=False), set())

    def test_header_edit_selects_transitive_includers(self):
        self.edit("targets/esp32c3/baseline/main/rate_helpers/sub/y.h")
        # a includes x.h, which includes sub/y.h; c includes it under #if 0 (counted: superset).
        self.assertEqual(self.selected(), {"a", "c"})
        self.assertIn("header targets/esp32c3/baseline/main/rate_helpers/sub/y.h", self.result["groups"])

    def test_include_matching_is_by_path_suffix(self):
        self.edit("targets/esp32c3/baseline/main/rate_helpers/other/y.h")  # nobody includes "other/y.h" or "y.h"
        self.assertEqual(self.selected(), set())
        self.assertIn("targets/esp32c3/baseline/main/rate_helpers/other/y.h", self.result["ignored"])

    def test_include_matches(self):
        m = affected.include_matches
        self.assertTrue(m("b/m/net80211/ic.h", "b/m/x.c", "net80211/ic.h"))
        self.assertTrue(m("b/m/ic.h", "b/m/x.c", "ic.h"))
        self.assertFalse(m("b/m/xic.h", "b/m/x.c", "ic.h"))
        self.assertTrue(m("b/ic.h", "b/m/x.c", "../ic.h"))
        self.assertTrue(m("b/m/ic.h", "b/m/x.c", "./ic.h"))

    def test_shared_verifier_code_selects_its_bodies_only(self):
        self.edit(f"{RV}/verify.py")
        self.assertEqual(self.selected(), {"a", "b", "c"})
        self.edit(f"{RV}/wave7_callbacks.py")  # callbacks are not narrowed (shared by families)
        self.assertEqual(self.selected(), {"a", "b", "c"})

    def test_python_counts_only_for_the_verifiers_that_import_it(self):
        self.edit(f"{RV}/btdm_world.py")
        self.assertEqual(self.selected(), {"bf"})
        self.tearDown(); self.setUp()
        self.edit(f"{RV}/some_search_tool.py")  # in the directory, imported by no verifier
        self.assertEqual(self.selected(), set())

    def test_python_closure_follows_static_lazy_and_dynamic_imports(self):
        files, dirs = affected.python_closure(self.root, f"{RV}/verify.py")
        self.assertTrue({f"{RV}/catalog.py", f"{RV}/targets.py", f"{RV}/wave7_callbacks.py",
                         f"{RV}/case_families/fa.py", f"{RV}/case_families/shared.py"} <= files)
        self.assertNotIn(f"{RV}/btdm_world.py", files)
        self.edit(f"{RV}/btdm_world.py", text="import importlib\ndef f(n):\n    return importlib.import_module(n)\n")
        files, dirs = affected.python_closure(self.root, f"{RV}/verify_btdm_flash.py")
        self.assertEqual(dirs, {f"{RV}/"})  # an unnamed dynamic import takes the whole directory

    def test_leaf_campaign_code_reaches_both_verifiers(self):
        self.edit(f"{LEAF}/support.S")
        self.assertEqual(self.selected(), {"a", "b", "c", "bf", "leaf"})
        self.tearDown(); self.setUp()
        self.edit(f"{LEAF}/verify.py")
        self.assertEqual(self.selected(), {"leaf"})

    def test_family_module_selects_family_and_importers(self):
        self.edit(f"{RV}/case_families/fa.py")
        self.assertEqual(self.selected(), {"a", "b"})  # fb imports fa
        self.tearDown(); self.setUp()
        self.edit(f"{RV}/case_families/fc.py")
        self.assertEqual(self.selected(), {"c"})

    def test_family_helper_nobody_imports_falls_back_to_the_verifier(self):
        self.edit(f"{RV}/case_families/shared.py")
        self.assertEqual(self.selected(), {"a", "b", "c"})
        self.assertTrue(any("treated as verifier code" in n for n in self.result["notes"]))

    def test_family_module_imported_outside_families_falls_back(self):
        self.edit(f"{RV}/verify.py", text="import catalog\nfrom case_families import fc\n")
        self.base = sh(self.root, "git", "rev-parse", "HEAD").strip()
        self.edit(f"{RV}/case_families/fc.py")
        self.assertEqual(self.selected(), {"a", "b", "c"})

    def test_catalog_targets_line_selects_that_body(self):
        cat = self.root / f"{RV}/catalog.py"
        self.edit(f"{RV}/catalog.py", text=cat.read_text().replace('"int", "void", "fb"', '"int", "uint8_t", "fb"'))
        self.assertEqual(self.selected(), {"b"})

    def test_catalog_single_quoted_targets_line_selects_that_body(self):
        cat = self.root / f"{RV}/catalog.py"
        text = cat.read_text().replace('"c": ("c.o", "int", "void", "fc", ()),',
                                       "'c': ('c.o', 'int', 'void', 'fc', ()),")
        self.edit(f"{RV}/catalog.py", text=text)
        self.base = sh(self.root, "git", "rev-parse", "HEAD").strip()
        self.edit(f"{RV}/catalog.py", text=text.replace("'int', 'void', 'fc'", "'int', 'void *', 'fc'"))
        self.assertEqual(self.selected(), {"c"})

    def test_catalog_other_lines_select_the_verifier(self):
        cat = self.root / f"{RV}/catalog.py"
        self.edit(f"{RV}/catalog.py", text=cat.read_text().replace('("libx.a", ())', '("liby.a", ())'))
        self.assertEqual(self.selected(), {"a", "b", "c"})

    def test_case_file_selects_its_body(self):
        self.edit(f"{RV}/btdm_cases/b.json", text='{"x": 1}\n')
        self.assertEqual(self.selected(), {"b"})
        self.tearDown(); self.setUp()
        self.edit(f"{RV}/btdm_cases/zzz.json", text='{"x": 1}\n')  # no body named zzz: data of the directory
        self.assertEqual(self.selected(), {"a", "b", "c", "bf"})

    def test_ledger_entry_change_selects_the_body(self):
        ledger = json.loads((self.root / "ledger/esp32c3.json").read_text())
        ledger["entries"]["c"]["coverage"] = "x"
        self.edit("ledger/esp32c3.json", text=json.dumps(ledger))
        self.assertEqual(self.selected(), {"c"})

    def test_archive_pins_select_everything(self):
        self.edit("sdk/c3-radio-archives.sha256")
        self.assertEqual(self.selected(), {"a", "b", "c", "bf", "leaf"})

    def test_docs_evidence_and_tests_select_nothing(self):
        self.edit(f"{RV}/README.md")
        self.edit("evidence/run-01/README.md")
        self.edit(f"{RV}/test_new.py", text="\n")
        self.edit("tools/lanes/merge.py")
        self.assertEqual(self.selected(), set())
        self.assertEqual(len(self.result["ignored"]), 4)

    def test_summary_names_each_group(self):
        self.edit("targets/esp32c3/baseline/main/rate_helpers/x.h")
        self.selected()
        text = affected.summary(self.result)
        self.assertIn("1 bodies selected".replace("1 bodies", "1 body"), text)
        self.assertIn("header targets/esp32c3/baseline/main/rate_helpers/x.h: a", text)


class RealTree(unittest.TestCase):
    """Spot checks against the real include graph (committed tree, read-only)."""

    @classmethod
    def setUpClass(cls):
        cls.index = affected.include_index(ROOT, worktree=False, cache_path="local/regress/include-cache-test.json")

    def test_ic_h_selects_its_includers(self):
        header = "targets/esp32c3/baseline/main/rate_helpers/net80211/ic.h"
        reached = affected.includers([header], self.index)
        direct = sh(ROOT, "git", "grep", "-l", "-E", r'#\s*include\s*"(net80211/)?ic\.h"', "--", "*.c").split()
        self.assertGreater(len(direct), 300)
        self.assertEqual(set(direct) - set(reached), set())
        self.assertIn("targets/esp32c3/baseline/main/rate_helpers/cnx_auth_done.c", reached)

    def test_unrelated_header_does_not_select_ic_h_includers(self):
        reached = affected.includers(["targets/esp32c3/baseline/main/rate_helpers/no/such/header_zz.h"], self.index)
        self.assertEqual(reached, {})

    def test_verifier_roots_cover_leaf_campaign_for_parallel_verifiers(self):
        for d in ("tools/parallel-rate", "tools/parallel-channel", "bench/channel-policy",
                  "tools/parallel-queue", "tools/rate-negotiation"):
            self.assertIn("tools/leaf-campaign/", affected.verifier_roots(d))
            self.assertIn("tools/build-wifi-archive.py", affected.verifier_roots(d))
            self.assertIn("tools/reach-receipts/", affected.verifier_roots(d))
        self.assertIn("tools/reach-receipts/", affected.verifier_roots("tools/leaf-campaign"))
        rv = affected.verifier_roots("oracle/rv32")
        self.assertTrue(affected.under("oracle/rv32/verify_btdm_flash.py", rv))
        self.assertTrue(affected.under("tools/leaf-campaign/support.S", rv))
        self.assertFalse(affected.under("tools/leaf-campaign/verify.py", rv))

    def test_verifier_dirs_reference_no_unlisted_analysis_dir(self):
        # A verifier that starts loading another tools/ directory must be listed in VERIFIER_ROOTS.
        dirs = {p.name for p in (ROOT / "tools").iterdir() if p.is_dir()} - {"fixtures", "lanes", "__pycache__"}
        for script_dir in affected.VERIFIER_ROOTS:
            roots = affected.verifier_roots(script_dir)
            for path in sh(ROOT, "git", "ls-files", script_dir).split():
                if not path.endswith(".py") or Path(path).name.startswith("test_"):
                    continue
                code = "\n".join(l for l in (ROOT / path).read_text().splitlines() if not l.lstrip().startswith("#"))
                for d in dirs:
                    if f'"{d}"' in code or f'"{d}/' in code or f"/ '{d}'" in code:
                        listed = any(r.startswith(f"tools/{d}") for r in roots)
                        self.assertTrue(listed or path.endswith(("integration_targets.py",)),
                                        f"{path} loads tools/{d}, not in VERIFIER_ROOTS[{script_dir}]")


if __name__ == "__main__":
    unittest.main()
