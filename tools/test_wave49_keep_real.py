# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave49's per-target real callees (wave49_callbacks.KEEP_REAL) change only their own target.

sc_get_ssid_passwd links the retail sc_decode_data and sc_decode_data.part.0 unstubbed, in both
images (C3 snowball 07, coordinator approval 2026-12-19). This checks that
- KEEP_REAL names only that target, only wave49 callbacks, and has a section list, and sc_cases.py's
  in-domain search screen (SCREENED) is opt-in for that target only;
- with the toolchain: other wave49 bodies (a sample) build byte-identical retail and candidate
  images with KEEP_REAL in force and with it emptied, so their receipts cannot change;
- sc_get_ssid_passwd's two images carry identical sc_decode_data bytes (the grade stays on the
  body), and neither image keeps a stub for them.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
SAMPLE = ("sc_recv_completed", "KISS_Deal_with_ht20", "sc_wifi_scan_done")

TABLE = r"""
import sys
sys.path.insert(0, sys.argv[1])
import wave49_callbacks as w
assert set(w.KEEP_REAL) == {"sc_get_ssid_passwd"}, w.KEEP_REAL
assert set(w.KEEP_REAL_SECTIONS) == set(w.KEEP_REAL)
for target, names in w.KEEP_REAL.items():
    assert target not in names
    for n in names:
        assert n in w.CALLBACKS, n
        assert ".text." + n in w.KEEP_REAL_SECTIONS[target], n
# The search's in-domain screen is opt-in for the same body only: other pinned pools are unchanged.
import sc_cases
assert sc_cases.SCREENED == {"sc_get_ssid_passwd"}, sc_cases.SCREENED
print("ok")
"""

CHECK = r"""
import sys, tempfile
from pathlib import Path
import importlib.util
sys.path.insert(0, sys.argv[1])
_spec = importlib.util.spec_from_file_location("rv32_verify", Path(sys.argv[1]) / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)            # as case_search.py loads it (the name verify is taken)
import wave49_callbacks as w
from elftools.elf.elffile import ELFFile
SRC = Path(sys.argv[2])
sample = sys.argv[3].split(",")


def images(name, keep):
    keep, saved = dict(keep), dict(w.KEEP_REAL)
    w.KEEP_REAL.clear()
    w.KEEP_REAL.update(keep)
    try:
        d = Path(tempfile.mkdtemp())
        code, error = V.build(d, name, SRC / f"{name}.c")
        assert not code, (name, error)
        return (d / "retail.elf").read_bytes(), (d / "candidate.elf").read_bytes(), d
    finally:
        w.KEEP_REAL.clear()
        w.KEEP_REAL.update(saved)


for name in sample:
    a = images(name, w.KEEP_REAL)
    b = images(name, {})
    assert a[0] == b[0] and a[1] == b[1], ("image changed", name)


def body(elf, sym):
    with open(elf, "rb") as fh:
        e = ELFFile(fh)
        s = [x for x in e.get_section_by_name(".symtab").get_symbol_by_name(sym) or ()
             if x["st_info"]["type"] == "STT_FUNC" and x["st_size"]]
        assert len(s) == 1, (elf, sym, len(s))
        s = s[0]
        for sec in e.iter_sections():
            lo = sec["sh_addr"]
            if sec["sh_type"] == "SHT_PROGBITS" and sec["sh_flags"] & 2 and lo <= s["st_value"] < lo + sec["sh_size"]:
                off = s["st_value"] - lo
                return sec.data()[off:off + s["st_size"]], s["st_value"]
    raise AssertionError((elf, sym))


_, _, d = images("sc_get_ssid_passwd", w.KEEP_REAL)
for sym in ("sc_decode_data", "sc_decode_data.part.0"):
    r, ra = body(d / "retail.elf", sym)
    c, ca = body(d / "candidate.elf", sym)
    assert r == c and len(r) > 8, (sym, len(r), len(c))
    assert not (w.CALLBACK_BASE <= ra < w.CALLBACK_BASE + w.STUB_STRIDE * len(w.CALLBACKS)), sym
print("ok", len(sample))
"""


def _uv(script, *args):
    return subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                           "python", "-B", "-c", script, str(RV), *args], capture_output=True, text=True, cwd=ROOT)


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class KeepRealTable(unittest.TestCase):
    def test_only_sc_get_ssid_passwd_and_well_formed(self):
        p = _uv(TABLE)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("ok", p.stdout)


@unittest.skipUnless(shutil.which("uv") and shutil.which("riscv32-esp-elf-gcc") and os.environ.get("IDF_PATH"),
                     "needs uv, ESP-IDF and its toolchain")
class KeepRealBuild(unittest.TestCase):
    def test_other_targets_unchanged_and_bodies_identical(self):
        p = _uv(CHECK, str(ROOT / "targets/esp32c3/baseline/main/rate_helpers"), ",".join(SAMPLE))
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertIn("ok", p.stdout)


_needs.apply(globals())
