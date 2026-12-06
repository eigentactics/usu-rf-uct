# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh callback traces call a value "RODATA" only if it is a real image address.

wave51_callbacks._arg_class (used by wave50 and wave51) used to turn every recorded callee
argument in [0x10000, 0x20000) into "RODATA", so a timer period of 100000 ms (0x186a0) and
one of 90000 compared equal (libmesh-rodata-01). With machine.image_addrs (verify.Machine
builds it for wave50/wave51) only addresses into the machine's own image are classed; a
machine without it keeps the old window rule. seqdiff's MeshMember.normalize_trace_on does
the same for [0x20000, 0x2B000). They need uv (unicorn), as the callbacks module does.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UV = ["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python3", "-B", "-c"]

SCRIPT = r'''
import sys
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
import wave51_callbacks as W
import members

class Addrs:
    def __contains__(self, v):
        return v in (0x10400, 0x205f0)

class Old: pass
class New:
    image_addrs = Addrs()

old, new = Old(), New()
assert [W._arg_class(old, v) for v in (0x186a0, 0x15f90, 0x10400, 5, 0x800010)] == ["RODATA"] * 3 + [5, "SP"]
assert [W._arg_class(new, v) for v in (0x186a0, 0x15f90, 0x10400, 5, 0x800010)] == [0x186a0, 0x15f90, "RODATA", 5, "SP"]
m = members.MESH_MEMBERS["mesh_parent"]
calls = (("osi_slot_148", 0x205f0, 0x249f0, 0x2b000), ("log_write", 0x205f0))
assert m.normalize_trace(calls) == (("osi_slot_148", "RODATA", "RODATA", 0x2b000), ("log_write", 0x205f0))
assert m.normalize_trace_on(old, calls) == m.normalize_trace(calls)
assert m.normalize_trace_on(new, calls) == (("osi_slot_148", "RODATA", 0x249f0, 0x2b000), ("log_write", 0x205f0))
print("ok")
'''


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class ArgClass(unittest.TestCase):
    def test_only_image_addresses_are_rodata(self):
        out = subprocess.run([*UV, SCRIPT, str(ROOT / "oracle/rv32"), str(ROOT / "tools/seqdiff")],
                             capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("ok", out.stdout)


if __name__ == "__main__":
    unittest.main()
