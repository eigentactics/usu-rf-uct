# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The verifiers compare a1, the high word of a two-register result, from the catalog type.

A body whose C returns the right low word (a0) but the wrong high word (a1) must fail:
  - phy_corr_get_pwr declared uint32_t (the C before evidence/ret64): retail
    returns the 64-bit sum >> 18, so a0 matches and a1 does not;
  - r_rwip_time_get wrapped to flip bit 0 of a1 (rwip_time_t {hs, hus}).
Both pass unmutated. The verifier runs need uv, the RISC-V toolchain and the pinned SDK.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SDK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components/esp_wifi/lib/esp32c3/libpp.a"
sys.path.insert(0, str(ROOT / "tools"))  # tools/ is already on sys.path under discover
import syspath_guard  # noqa: E402

with syspath_guard.rv32_capacity(ROOT / "evidence/ret64"):
    import ret_width
    import a1_mutants

# rv32-capacity and fixtures/ret64 stay on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = lambda: syspath_guard.enter(ROOT / "evidence/ret64")
tearDownModule = syspath_guard.leave


def _toolchain():
    if not shutil.which("uv") or not SDK.is_file():
        return False
    if shutil.which("riscv32-esp-elf-gcc"):
        return True
    return bool(list((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(
        "*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc")))


class PairTypes(unittest.TestCase):
    def test_types(self):
        for t in ("uint64_t", "int64_t", "const uint64_t", "unsigned long long", "long long", "double", "rwip_time_t"):
            self.assertTrue(ret_width.is_pair_type(t), t)
        for t in ("uint32_t", "int", "void", "uint64_t *", "float", "struct esf_buf *", None, ""):
            self.assertFalse(ret_width.is_pair_type(t), t)

    def test_catalog_drives_pair_return(self):
        for name in ("hal_get_tsf_time", "esp_wifi_get_tsf_time", "esp_mesh_get_tsf_time",
                     "ftm_resp_get_burst_inst_delay", "phy_corr_get_pwr", "r_rwip_time_get", "rwip_time_get_us"):
            self.assertTrue(ret_width.catalog_pair(name), name)
            self.assertTrue(ret_width.pair_return(name), name)
        for name in ("scan_get_type", "phy_corr_pwr_sum", "hal_is_sta_tsf_active", "wifi_get_tsf_time_process"):
            self.assertFalse(ret_width.pair_return(name), name)
        self.assertTrue(ret_width.pair_return("anything", overrides={"anything"}))

    def test_ledger_c_type(self):
        # The ledger's accepted C names the type even where a catalog entry is absent.
        self.assertTrue(ret_width.ledger_pair("r_rwip_time_get"))
        self.assertTrue(ret_width.ledger_pair("hal_get_tsf_time"))
        self.assertFalse(ret_width.ledger_pair("scan_get_type"))


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class HighWordMustFail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="ret64-test-")
        cls.work = Path(cls.tmp.name)
        # Symlinked include directories: quoted includes resolve as for the ledger source.
        for sub in HELPERS.iterdir():
            if sub.is_dir():
                (cls.work / sub.name).symlink_to(sub)
        cls.env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def grade(self, name, text, tag):
        src = self.work / f"{name}__{tag}.c"
        src.write_text(text)
        receipt = self.work / f"{name}__{tag}.json"
        p = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/verify.py"),
                            name, str(src), "--receipt", str(receipt)],
                           cwd=ROOT, capture_output=True, text=True, env=self.env)
        data = json.loads(receipt.read_text())
        return p.returncode, data.get("verification", data)

    def assert_high_word_caught(self, name, original, mutant):
        code, ok = self.grade(name, original, "orig")
        self.assertEqual((code, ok.get("outcome")), (0, "accepted"), ok.get("diagnostic"))
        code, bad = self.grade(name, mutant, "mutant")
        self.assertEqual(bad.get("outcome"), "behavior_failure", bad)
        self.assertNotEqual(code, 0)
        diag = bad["diagnostic"]
        expected, observed = diag["return_expected"], diag["return_observed"]
        self.assertEqual(expected[0], observed[0], "the mutant must keep the low word")
        self.assertNotEqual(expected[1], observed[1])

    def test_phy_corr_get_pwr_declared_uint32(self):
        original = (HELPERS / "phy_corr_get_pwr.c").read_text()
        mutant = original.replace("uint64_t phy_corr_get_pwr(void)", "uint32_t phy_corr_get_pwr(void)") \
                         .replace("return sum >> 18;", "return (uint32_t)(sum >> 18);")
        self.assertNotEqual(mutant, original)
        self.assert_high_word_caught("phy_corr_get_pwr", original, mutant)

    def test_rwip_time_get_flipped_hus(self):
        original = (HELPERS / "r_rwip_time_get.c").read_text()
        self.assert_high_word_caught("r_rwip_time_get", original, a1_mutants.mutant(original, "r_rwip_time_get"))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
