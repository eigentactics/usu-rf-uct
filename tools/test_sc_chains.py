# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""oracle/rv32/sc_pipeline.py: libsmartconfig chains replay fail-closed, and its build() opt-ins
leave every other target unchanged (coordinator, 2026-12-18).

- Hermetic: verify.build's retail_object / keep_real / extra_roots default to off, and only
  sc_pipeline.py passes them.
- With uv, ESP-IDF (IDF_PATH) and the generated oracle tables: the pipeline selftest replays a
  real chain and rejects a mutated state word, a chain step whose image stubs an archive body, a
  frame before sniffing starts and an event for an unarmed timer. A clean clone has no generated
  tables: there tier 2's tools/check-case-pools.sh generates them, runs the same selftest and
  replays every stored chain (oracle/rv32/sc_chains/*.json), so the replay is a fresh-clone gate.
- Tier 3: receipts verify.py writes now are byte-identical (apart from the oracle_files hashes) to
  those of the oracle as it was just before the opt-ins, for wave49 and other families. Skips when
  other oracle files changed since."""
import ast
import os
import shutil
import subprocess
import unittest
from pathlib import Path

import test_read_seq as base_test

ROOT = Path(__file__).resolve().parent.parent
VERIFY = ROOT / "oracle/rv32/verify.py"
PIPELINE = ROOT / "oracle/rv32/sc_pipeline.py"
OPT_INS = ("retail_object", "keep_real", "extra_roots")
CHANGED = {"oracle/rv32/verify.py", "oracle/rv32/sc_pipeline.py", "tools/test_sc_chains.py"}


class BuildOptInsAreInert(unittest.TestCase):
    def test_defaults_are_off(self):
        tree = ast.parse(VERIFY.read_text())
        build = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build")
        args = build.args
        defaults = dict(zip([a.arg for a in args.args][-len(args.defaults):], args.defaults))
        self.assertEqual(ast.literal_eval(defaults["retail_object"]), None)
        self.assertEqual(ast.unparse(defaults["keep_real"]), "frozenset()")
        self.assertEqual(ast.literal_eval(defaults["extra_roots"]), ())

    def test_only_the_pipeline_passes_them(self):
        users = set()
        # oracle/rv32 only: build() is the RV32 oracle's, and oracle/xtensa uses newer f-string syntax that
        # Python 3.10 (a CI tier-1 version) cannot parse.
        for path in (ROOT / "oracle" / "rv32").rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(), str(path))):
                if isinstance(node, ast.Call) and any(k.arg in OPT_INS for k in node.keywords):
                    users.add(path.relative_to(ROOT).as_posix())
        self.assertEqual(users, {"oracle/rv32/sc_pipeline.py"})


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH")
                     and (ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF v6.1.1 (IDF_PATH) and the generated oracle tables; in a clean clone "
                     "tier 2's tools/check-case-pools.sh runs this selftest and replays oracle/rv32/sc_chains")
class ChainsReplayFailClosed(unittest.TestCase):
    def test_selftest(self):
        proc = subprocess.run(["uv", "run", "-q", "--script", str(PIPELINE), "selftest"], cwd=ROOT,
                              capture_output=True, text=True, timeout=1800)
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
        out = proc.stdout
        for label in ("mutated state word", "stubbed sc_* step", "frame before sniffing", "unarmed timer",
                      "pointer into the allocator window"):
            self.assertIn(f"selftest: {label}: rejected", out)
        self.assertTrue(out.rstrip().endswith("selftest: ok"), out[-500:])


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH")
                     and (ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF v6.1.1 (IDF_PATH) and the generated oracle tables (tier 3)")
class OtherTargetsUnchanged(base_test.OtherTargetsUnchanged):
    BODIES = ("sms4_crypt", "ppTxPkt", "sc_add_bss", "esp_smartconfig_start_local", "sc_wifi_scan_done")

    def setUp(self):
        log = base_test.git("log", "--format=%H", "-S", "extra_roots", "--", "oracle/rv32/verify.py")
        commits = log.stdout.split()
        if log.returncode or not commits:
            self.skipTest("the build() opt-ins are not committed yet (run after committing)")
        self.base = commits[-1] + "^"
        diff = base_test.git("diff", "--name-only", self.base, "--", *base_test.ORACLE_PATHS)
        if diff.returncode:
            self.skipTest(f"git diff failed: {diff.stderr.strip()}")
        other = set(diff.stdout.split()) - CHANGED
        if other:
            self.skipTest(f"oracle files changed since the pipeline opt-ins: {sorted(other)[:5]}")


if __name__ == "__main__":
    unittest.main()
