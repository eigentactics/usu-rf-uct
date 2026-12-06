# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""btdm_flash_search.py --auto-seeds: discovery re-finds pass 2's hand-chosen seed slots (ruling #1166).

Pass 2 (fixtures/search-btflash) chose each seed by hand: the global a body's first tests read
where the fixture leaves the shared fill or NULL. Automatic discovery must reach the same
choice from the generic runs alone, or its seeds are not the same domain. Runs the search under
uv (unicorn) and needs the ESP-IDF toolchain to build the four bodies.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEARCH = ROOT / "oracle/rv32/btdm_flash_search.py"
LIVE = bool(shutil.which("uv") and shutil.which("riscv32-esp-elf-gcc") and os.environ.get("IDF_PATH"))

# body -> (pass 2's hand slot, getters pass 2 gave a seed block)
PASS2 = {
    "r_lld_adv_frm_isr": ("lld_adv_env+0x0", []),
    "f_hci_le_ext_create_con_cmd_handler": ("p_llm_env+0x0", ["r_sdk_config_get_opts"]),
    "r_lld_scan_process_pkt_rx_ext_adv": ("lld_scan_env+0x0", []),
    "r_flash_identify": ("flash_env+0x0", []),
}


@unittest.skipUnless(LIVE, "needs uv, ESP-IDF and its toolchain")
class Pass2Choices(unittest.TestCase):
    def test_discovery_refinds_the_hand_seeds(self):
        out = subprocess.run(["uv", "run", "-q", "--script", str(SEARCH), "--discover", *PASS2],
                             cwd=ROOT, capture_output=True, text=True, timeout=900, check=True).stdout
        rows = {r["function"]: r for r in map(json.loads, out.splitlines()) if r.get("function")}
        for fn, (slot, getters) in PASS2.items():
            self.assertEqual(rows[fn]["auto_slots"][0], slot, fn)
            self.assertEqual(rows[fn]["auto_getters"], getters, fn)
            # a per-activity table is one slot, however many of its entries the run read
            self.assertEqual(len(rows[fn]["auto_slots"]), len(set(s.split("+")[0] for s in rows[fn]["auto_slots"])), fn)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
