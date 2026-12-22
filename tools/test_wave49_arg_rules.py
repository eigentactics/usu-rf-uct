# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Controls for the wave49 argument and argument-memory screen (audit A-1222-full; coordinator rulings
2026-12-22; targets._W49_ARG_RULES, _w49_arg_domain).

- sc_set_key / sc_add_bss: a NULL a0 is labelled, a non-NULL one is not; no twin.
- sc_ieee80211_data_extract: a length outside [123, 1196] and an AP node (sc_get_apinfo's record) whose cipher
  byte is 12 are labelled; 123, 1196 and cipher 255 are not; no twin.
- sc_wifi_scan_done: a scan status other than 0/1 is labelled, with a twin holding 1 and one holding 0.
- sc_get_ssid_passwd: a slot of 5 is labelled; its twins hold slot 1 and 0, and the moved-slot twins carry the
  1248-byte table the case's own slot pointed at; an enable_log byte of 0x19 is labelled with twins 1 and 0.
- Mutation: with the rules removed, none of these cases is labelled (the screen is what labels them).
Needs uv and Unicorn (the wave49 fixture module imports it)."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]

CHECK = r"""
import json, sys
from pathlib import Path
here = Path(sys.argv[1]); sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "case_families"))
import targets as T, wave49_callbacks as W, domain_label
A = 0x400000
out = {}

def run(name, args, pokes=()):
    mem = bytearray(0x4000)
    for off, width, v in pokes:
        mem[off:off + width] = (v & ((1 << 8 * width) - 1)).to_bytes(width, "little")
    scr = T._w49_arg_domain(name, A)
    a, m = scr((tuple(args), T.CaseMemory(bytes(mem))))
    return domain_label.reason_of(m), [(list(t[0]), bytes(t[1])) for t in scr.twins]

out["set_key"] = [run("sc_set_key", [0, 16])[0], run("sc_set_key", [A + 0x100, 16])[0]]
out["add_bss"] = [run("sc_add_bss", [0])[0], run("sc_add_bss", [A + 0x100])]
ap = 0x3400
apslot = W.RET_MAP["sc_get_apinfo"] - A
de = lambda n, c: run("sc_ieee80211_data_extract", [A + 0x3200, n, 2, A + 0x3300],
                      [(apslot, 4, A + ap), (ap + 48, 1, c), (ap + 49, 1, c)])
out["extract"] = [de(n, 3)[0] for n in (100, 122, 123, 1196, 1197)] + [de(500, 12)[0], de(500, 255)[0]]
out["extract_twins"] = len(de(100, 3)[1])
why, twins = run("sc_wifi_scan_done", [A + 0x2800, 0x10])
out["scan_done"] = [why, [t[0][1] for t in twins], run("sc_wifi_scan_done", [A + 0x2800, 1])[0]]
cfg = W.LAYOUT["g_config_data"][1]
snif = W.LAYOUT["SnifGlob"][1] + 24
table5 = bytes((i * 7 + 3) & 0xff for i in range(1248))
src = 0x1000 + 40 + 1248 * 5
why, twins = run("sc_get_ssid_passwd", [5], [(cfg, 4, A + 0x1000), (snif, 1, 1)] + [(src + i, 1, b) for i, b in enumerate(table5)])
out["slot"] = [why, [t[0][0] for t in twins],
               [t[0][0] for t in twins if t[1][0x1028 + 1248 * t[0][0]:][:1248] == table5]]
why, twins = run("sc_get_ssid_passwd", [1], [(cfg, 4, A + 0x1000), (snif, 1, 0x19)])
out["log"] = [why, [t[1][snif] for t in twins], run("sc_get_ssid_passwd", [0], [(cfg, 4, A + 0x1000)])[0]]
T._W49_ARG_RULES.clear()
out["mutation"] = [run("sc_set_key", [0, 16])[0], de(100, 12)[0], run("sc_wifi_scan_done", [A, 0x10])[0],
                   run("sc_get_ssid_passwd", [5], [(snif, 1, 0x19)])[0]]
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class Wave49ArgRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-3000:])
        cls.r = json.loads(p.stdout.strip().splitlines()[-1])

    def test_nonnull_arguments(self):
        null, ok = self.r["set_key"]
        self.assertRegex(null, r"^sc_set_key a0 \(key\) NULL: .*\(value 0x0; audit A-1222-full\)$")
        self.assertIsNone(ok)
        null, (ok, twins) = self.r["add_bss"]
        self.assertIn("sc_add_bss a0 (scan node) NULL", null)
        self.assertIsNone(ok)
        self.assertEqual(twins, [])

    def test_extract_length_and_cipher(self):
        l100, l122, l123, l1196, l1197, c12, c255 = self.r["extract"]
        for why in (l100, l122, l1197):
            self.assertIn("a1 (length) outside [123, 1196]", why)
        self.assertIsNone(l123)
        self.assertIsNone(l1196)
        self.assertIn("AP node cipher byte", c12)
        self.assertIn("value 0xc;", c12)
        self.assertIsNone(c255)
        self.assertEqual(self.r["extract_twins"], 0)

    def test_scan_status(self):
        why, twins, one = self.r["scan_done"]
        self.assertIn("a1 (scan status) not 0/1", why)
        self.assertEqual(sorted(twins), [0, 1])
        self.assertIsNone(one)

    def test_slot_and_enable_log(self):
        why, slots, moved = self.r["slot"]
        self.assertIn("a0 (packet slot) not 0/1", why)
        self.assertEqual(sorted(set(slots)), [0, 1])
        self.assertEqual(sorted(moved), [0, 1])   # one moved-slot twin per admitted slot
        why, logs, zero = self.r["log"]
        self.assertIn("SnifGlob+24 (enable_log) not 0/1", why)
        self.assertEqual(sorted(logs), [0, 1])
        self.assertIsNone(zero)

    def test_mutation_without_rules_labels_nothing(self):
        self.assertEqual(self.r["mutation"], [None, None, None, None])


if __name__ == "__main__":
    unittest.main()
