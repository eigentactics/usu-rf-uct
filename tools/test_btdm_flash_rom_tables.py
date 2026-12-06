# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The flash-only ROM table shim must fill every slot a flash-build C body calls through.

Shared rate_helpers/ bodies call controller functions through r_plf_funcs_p,
r_modules_funcs_p and r_ip_funcs_p; in the flash-only build those point at the tables of
targets/esp32c3/baseline/main/btdm_flash_rom_tables.c. The RV32 oracles fill the tables from the
wave59_callbacks slot map, so a slot the shim leaves NULL passes every oracle and jumps
to 0 on the board (r_lld_cca_chan_sel_1 -> ip_funcs[598] on the first connection event).
"""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
SHIM = ROOT / "targets/esp32c3/baseline/main/btdm_flash_rom_tables.c"
TABLES = {"plf": "plf_funcs", "modules": "modules_funcs", "ip": "ip_funcs"}
# Uses that test the slot for NULL before calling it (retail flash calls the function
# directly; the shim has no name for the slot).
NULL_GUARDED = {("ip", 632, "targets/esp32c3/baseline/main/rate_helpers/r_lld_adv_pkt_rx_connect_ind_hack.c")}

DIRECT = re.compile(r"r_(plf|modules|ip)_funcs_p\s*\)?\s*\[\s*(\d+)\s*(/\s*4\s*)?\]")
ALIAS = re.compile(r"(\w+)\s*=\s*\*\s*\(\s*void\s*\*\*\s*volatile\s*\*\s*\)\s*&\s*r_(plf|modules|ip)_funcs_p")


def filled_slots(text):
    out = {}
    for key, array in TABLES.items():
        body = re.search(rf"static void \*{array}\[\d+\] = \{{(.*?)\n\}};", text, re.S)[1]
        out[key] = {int(i) for i in re.findall(r"\[(\d+)\] = \(void \*\)\w+", body)}
    return out


def slot_uses(source_text):
    uses = {(m[1], int(m[2]) // (4 if m[3] else 1)) for m in DIRECT.finditer(source_text)}
    # A local alias of a table pointer (void **m = *(void **volatile *)&r_ip_funcs_p)
    # refers to the table of its latest assignment above the use.
    assignments = [(m.start(), m[1], m[2]) for m in ALIAS.finditer(source_text)]
    for alias in {a for _, a, _ in assignments}:
        for m in re.finditer(rf"\b{alias}\s*\)?\s*\[\s*(\d+)\s*(/\s*4\s*)?\]", source_text):
            table = [t for pos, a, t in assignments if a == alias and pos < m.start()]
            if table:
                uses.add((table[-1], int(m[1]) // (4 if m[2] else 1)))
    return uses


def flash_sources():
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    sources = {e["source"] for e in ledger.values()
               if e.get("archive") == "libbtdm_app_flash.a" and e.get("source")}
    sources |= {str(p.relative_to(ROOT)) for p in (ROOT / "targets/esp32c3/baseline/main/btdm_flash_helpers").glob("*.c")}
    return sorted(s for s in sources if (ROOT / s).is_file())


def null_slot_uses(shim_text, sources):
    filled = filled_slots(shim_text)
    return sorted((table, slot, src) for src in sources
                  for table, slot in slot_uses((ROOT / src).read_text(errors="ignore"))
                  if slot not in filled[table] and (table, slot, src) not in NULL_GUARDED)


class FlashRomTables(unittest.TestCase):
    def test_slot_parser(self):
        text = "x = r_ip_funcs_p[598]; y = ((f)r_modules_funcs_p[632 / 4]); " \
               "void **m = *(void **volatile *)&r_modules_funcs_p; m[171]; " \
               "m = *(void **volatile *)&r_plf_funcs_p; m[3];"
        self.assertEqual(slot_uses(text), {("ip", 598), ("modules", 158), ("modules", 171), ("plf", 3)})

    def test_every_called_slot_is_filled(self):
        sources = flash_sources()
        self.assertGreater(len(sources), 1000)
        self.assertEqual(null_slot_uses(SHIM.read_text(), sources), [])


if __name__ == "__main__":
    unittest.main()
