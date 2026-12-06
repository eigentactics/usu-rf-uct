# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""mesh_streams.py, the BLE Mesh stream proof, hashes the case file each body's verifier run reads.

Before 7f34d517 the tool targeted the ledger key, so `timeout_handler@rpr_cli.c.o` looked up
ble_mesh_cases/timeout_handler@rpr_cli.c.o.json, which never exists: every @-qualified
key's stream left its cases out and any change to them passed the proof. These tests run
the tool on a small repository (the real verifier, a two-body ledger and a copy of
timeout_handler.json) and check that
  - editing an rpr_cli.c.o case of timeout_handler.json changes that copy's stream and not
    the sar_cli.c.o copy's (the case is member-filtered);
  - a case file that no ledger body reads, or a body whose case file cannot be told from
    its section, makes the tool exit nonzero instead of writing hashes.
C3_MESH_STREAMS_TOOL=PATH runs another copy of the tool (the pre-fix one fails all three).
They need uv (pyelftools, unicorn), as the tool does.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import copy
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
TOOL = Path(os.environ.get("C3_MESH_STREAMS_TOOL") or ROOT / "evidence/search-btapp/mesh_streams.py")
UV = ["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python3", "-B"]
RPR, SAR, NONE = "timeout_handler@rpr_cli.c.o", "timeout_handler@sar_cli.c.o", "send_msg_with_none@rpr_cli.c.o"


@unittest.skipUnless(shutil.which("uv"), "needs uv (pyelftools, unicorn)")
class MeshStreams(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
        cls.cases = json.loads((RV / "ble_mesh_cases/timeout_handler.json").read_text())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="mesh-streams-test-")
        self.repo = Path(self.tmp.name)
        rv = self.repo / "oracle/rv32"
        rv.mkdir(parents=True)
        # The verifier reads ble_mesh_cases/ next to its own resolved path, so it is a copy;
        # the modules it imports are links to the real ones.
        for p in RV.iterdir():
            if p.name not in ("__pycache__", "ble_mesh_cases", "verify_ble_mesh.py"):
                (rv / p.name).symlink_to(p)
        shutil.copyfile(RV / "verify_ble_mesh.py", rv / "verify_ble_mesh.py")
        self.case_dir = rv / "ble_mesh_cases"
        self.case_dir.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, entries, cases=None):
        (self.repo / "ledger/esp32c3.json").write_text(json.dumps({"entries": entries}))
        for p in self.case_dir.iterdir():
            p.unlink()
        if cases is not None:
            (self.case_dir / "timeout_handler.json").write_text(json.dumps(cases))

    def streams(self):
        out = self.repo / "out.json"
        p = subprocess.run([*UV, str(TOOL), str(self.repo), str(out)], cwd=ROOT, capture_output=True, text=True)
        return p, (json.loads(out.read_text()) if p.returncode == 0 and out.is_file() else None)

    def test_at_key_stream_hashes_its_case_file(self):
        entries = {k: self.ledger[k] for k in (RPR, SAR)}
        self.write(entries, self.cases)
        p, before = self.streams()
        self.assertEqual(p.returncode, 0, p.stderr)
        edited = copy.deepcopy(self.cases)
        i = next(i for i, c in enumerate(edited["cases"]) if c.get("member") == "rpr_cli.c.o")
        edited["cases"][i]["args"][0] += 4
        self.write(entries, edited)
        p, after = self.streams()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotEqual(before[RPR][:2], after[RPR][:2], "an edited case must change its body's stream")
        self.assertGreater(before[RPR][0], before[SAR][0], "the rpr_cli.c.o-only cases must be run")
        self.assertEqual(before[SAR][:2], after[SAR][:2], "a case filtered to another member must not")

    def test_unread_case_file_fails_loudly(self):
        # send_msg_with_none has no case file (it runs the generic cases only), so nothing
        # reads timeout_handler.json: its cases would be in no stream.
        self.write({NONE: self.ledger[NONE]}, self.cases)
        p, out = self.streams()
        self.assertNotEqual(p.returncode, 0, "a case file no body reads must fail the proof")
        self.assertIn("timeout_handler.json", p.stderr)

    def test_body_without_text_section_fails_loudly(self):
        entry = dict(self.ledger[RPR])
        del entry["section"]
        self.write({RPR: entry}, self.cases)
        p, out = self.streams()
        self.assertNotEqual(p.returncode, 0, "the case file a body reads must not be guessed")
        self.assertIn(RPR, p.stderr)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
