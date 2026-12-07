# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: tools/c3_published_rebinds.py passes on this tree and catches a silent change to a published C3 source."""
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c3_published_rebinds as rb  # noqa: E402

HEADER = b"/*\n * SPDX-FileCopyrightText: 2026 X\n * SPDX-License-Identifier: Apache-2.0\n */\n"


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Tree:
    """A minimal tree: one receipt whose published file is its graded bytes plus the SPDX header."""

    def __init__(self, tmp):
        self.root = Path(tmp)
        (self.root / "src").mkdir()
        (self.root / "ledger/receipts/esp32c3").mkdir(parents=True)
        self.graded = b"int f(void) { return 1; }\n"
        self.write_source(HEADER + self.graded)
        self.receipt = {"ledger_key": "f", "source": {"path": "src/f.c", "sha256": sha(self.graded),
                                                       "published_sha256": sha(HEADER + self.graded)}}
        self.baseline = {"receipts": {}}
        self.save()

    def write_source(self, data):
        (self.root / "src/f.c").write_bytes(data)

    def save(self):
        (self.root / "ledger/receipts/esp32c3/f.json").write_text(json.dumps(self.receipt))
        (self.root / "ledger/esp32c3-published-baseline.json").write_text(json.dumps(self.baseline))

    def check(self):
        saved = rb.ROOT, rb.RECEIPTS, rb.BASELINE
        rb.ROOT, rb.RECEIPTS, rb.BASELINE = (self.root, self.root / "ledger/receipts/esp32c3",
                                             self.root / "ledger/esp32c3-published-baseline.json")
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = rb.check()
            return code, out.getvalue()
        finally:
            rb.ROOT, rb.RECEIPTS, rb.BASELINE = saved


def rebind(old, new, **over):
    rec = {"from": old, "to": new, "commit": "a" * 40, "rv32_object_sha256": "b" * 64,
           "reason": "Xtensa-only #ifndef __riscv branch; RV32 object byte-identical"}
    rec.update(over)
    return rec


class Rebinds(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.tree = Tree(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_this_tree_passes(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rb.check(), 0)

    def test_graded_bytes_with_the_header_need_nothing(self):
        self.assertEqual(self.tree.check()[0], 0)

    def test_an_edit_without_a_rebind_fails(self):
        edited = HEADER + self.tree.graded + b"#ifndef __riscv\n#endif\n"
        self.tree.write_source(edited)
        self.tree.receipt["source"]["published_sha256"] = sha(edited)
        self.tree.save()
        code, out = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn("has no published_rebind", out)

    def test_an_edit_with_a_rebind_passes_and_a_broken_chain_fails(self):
        old = self.tree.receipt["source"]["published_sha256"]
        edited = HEADER + self.tree.graded + b"#ifndef __riscv\n#endif\n"
        self.tree.write_source(edited)
        self.tree.receipt["source"]["published_sha256"] = sha(edited)
        self.tree.receipt["source"]["published_rebind"] = [rebind(old, sha(edited))]
        self.tree.save()
        self.assertEqual(self.tree.check()[0], 0)
        self.tree.receipt["source"]["published_rebind"] = [rebind(old, "c" * 64)]
        self.tree.save()
        self.assertIn("does not end at published_sha256", self.tree.check()[1])
        self.tree.receipt["source"]["published_rebind"] = [rebind(old, sha(edited), reason="")]
        self.tree.save()
        self.assertIn("malformed", self.tree.check()[1])

    def test_a_release_baseline_entry_cannot_move_silently(self):
        edited = HEADER + b"int f(void) { return 2; }\n"
        self.tree.write_source(edited)
        self.tree.receipt["source"]["published_sha256"] = sha(edited)
        self.tree.baseline = {"receipts": {"f": {"published_sha256": sha(edited), "path": "src/f.c"}}}
        self.tree.save()
        self.assertEqual(self.tree.check()[0], 0)
        moved = edited + b"/* again */\n"
        self.tree.write_source(moved)
        self.tree.receipt["source"]["published_sha256"] = sha(moved)
        self.tree.save()
        self.assertIn("moved from the release baseline", self.tree.check()[1])


if __name__ == "__main__":
    unittest.main()
