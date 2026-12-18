# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py read_seq: an opt-in per-target read sequence that must not change any other target.

- Only libpp bodies opt in (READ_SEQ_TARGETS), and the case attribute is inert elsewhere.
- Tier 3: for targets that do not opt in, the receipt verify.py writes now is byte-identical (apart
  from the oracle_files hashes, which name the changed files by design) to the one written by the
  oracle as it was just before READ_SEQ_TARGETS was added. The old oracle is taken from git; the
  check skips once other oracle files have changed since, because then the two oracles differ for
  other reasons. A wave31 (libpp) and a wave53 body are among the targets: those families share the
  MMIO read models the new hook is registered after."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
LIBPP_FAMILIES = {"wave31", "wave39", "wave40", "wave41", "wave42"}
# Files the read_seq change touched; any other oracle difference from the base skips the tier-3 check.
CHANGED = {"oracle/rv32/verify.py", "oracle/rv32/targets.py", "oracle/rv32/stream_hashes.py",
           "oracle/rv32/case_families/wave31.py", "oracle/rv32/case_families/wave40.py",
           "oracle/rv32/case_families/wave41.py", "oracle/rv32/case_families/wave42.py"}

# Everything verify.py reads from the repository besides the candidate source and the ledger.
ORACLE_PATHS = ("oracle", "tools/leaf-campaign", "tools/remove-getter-bodies.py", "tools/rom-survey")


def read_seq_targets():
    tree = ast.parse((RV / "verify.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "READ_SEQ_TARGETS" for t in node.targets):
            call = node.value
            return set(ast.literal_eval(call.args[0])) if call.args else set()
    raise AssertionError("verify.py defines no READ_SEQ_TARGETS")


def catalog_family(name):
    text = (RV / "catalog.py").read_text()
    m = re.search(r"""['"]%s['"]: \(['"][^'"]+['"], ['"][^'"]*['"], ['"][^'"]*['"], ['"](\w+)['"]""" % re.escape(name), text)
    return m.group(1) if m else None


class OptIn(unittest.TestCase):
    def test_only_libpp_bodies_opt_in(self):
        targets = read_seq_targets()
        self.assertTrue(targets)
        for name in targets:
            self.assertIn(catalog_family(name), LIBPP_FAMILIES, name)

    def test_case_memory_default_is_inert(self):
        sys.path.insert(0, str(RV))
        try:
            import targets
            self.assertIsNone(targets.CaseMemory(b"\0").read_seq)
            args, memory = targets.with_read_seq(((1,), b"\0\0"), {0x60033d14: (0, 1)})
            self.assertEqual(args, (1,))
            self.assertEqual(bytes(memory), b"\0\0")
            self.assertEqual(memory.read_seq, {0x60033d14: [0, 1]})
        finally:
            sys.path.pop(0)


def git(*argv):
    return subprocess.run(["git", *argv], cwd=ROOT, capture_output=True, text=True)


def base_commit():
    """The commit before the one that added READ_SEQ_TARGETS to verify.py, or None."""
    log = git("log", "--format=%H", "-S", "READ_SEQ_TARGETS", "--", "oracle/rv32/verify.py")
    commits = log.stdout.split()
    if log.returncode or not commits:
        return None
    return commits[-1] + "^"


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH")
                     and (ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF v6.1.1 (IDF_PATH) and the generated oracle tables (tier 3)")
class OtherTargetsUnchanged(unittest.TestCase):
    # wave53: a body graded from its tracked hand cases (bttm_cases/), so no generated pool is needed.
    BODIES = ("sms4_crypt", "hal_mac_set_addr", "ppTxPkt", "rw_le_v9_testmode_tx_init")

    def setUp(self):
        self.base = base_commit()
        if self.base is None:
            self.skipTest("READ_SEQ_TARGETS is not committed yet (run after committing)")
        diff = git("diff", "--name-only", self.base, "--", *ORACLE_PATHS)
        if diff.returncode:
            self.skipTest(f"git diff failed: {diff.stderr.strip()}")
        other = set(diff.stdout.split()) - CHANGED
        if other:
            self.skipTest(f"oracle files changed since the read_seq change: {sorted(other)[:5]}")

    def old_oracle(self, tmp):
        archive = subprocess.run(["git", "archive", self.base, *ORACLE_PATHS], cwd=ROOT, capture_output=True,
                                 check=True)
        tmp.mkdir(parents=True)
        subprocess.run(["tar", "-x", "-C", str(tmp)], input=archive.stdout, check=True)
        # Generated (untracked) tables and case pools are the same for both oracles.
        others = git("ls-files", "--others", "-z", "--", "oracle/rv32").stdout.split("\0")
        for rel in filter(None, others):
            if "__pycache__" in rel:
                continue
            dst = tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, dst)
        for rel in ("targets", "ledger", "sdk", "evidence/archives.sha256"):
            if (ROOT / rel).exists() and not (tmp / rel).exists():
                (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                (tmp / rel).symlink_to(ROOT / rel)
        return tmp

    def receipt(self, root, body, out):
        ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
        source = next(e["source"] for k, e in ledger.items() if k.split("@")[0] == body and e.get("source"))
        argv = ["uv", "run", "-q", "--script", "oracle/rv32/verify.py", body, str(ROOT / source),
                "--receipt", str(out)]
        proc = subprocess.run(argv, cwd=root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"{root}: {body}: {proc.stderr[-2000:]}")
        data = json.loads(out.read_text())
        data.pop("oracle_files", None)
        return json.dumps(data, indent=1, sort_keys=True)

    def test_receipts_match_the_oracle_before_read_seq(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.old_oracle(Path(tmp) / "old")
            for body in self.BODIES:
                with self.subTest(body=body):
                    self.assertEqual(self.receipt(ROOT, body, Path(tmp) / f"{body}.new.json"),
                                     self.receipt(old, body, Path(tmp) / f"{body}.old.json"))


if __name__ == "__main__":
    unittest.main()
