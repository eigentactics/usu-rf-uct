# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rom-survey/rom_tables.json: the net80211_funcs slots sit at the offsets net80211_funcs_init stores.

generate_rom_tables.parse_net80211_funcs read the slot order with a regex that also matched the
`#define SET_SLOT(field, fn)` line, so every slot was labelled one word late: offset 0 was a bogus
"field"/"fn" slot and offset 4 was named cnx_node_is_existing, which the archive's
net80211_funcs_init (libnet80211.a ieee80211_api.o) stores at +0. rom_equiv.py folds ROM calls
through net80211_funcs by these labels, so every such call compared against the wrong callee.
The expected offsets below are read from the pinned archive's net80211_funcs_init listing
(`sw a5,0(a0)` cnx_node_is_existing, `sw a5,4(a0)` cnx_node_search, `sw a5,8(a0)`
chm_is_at_home_channel, `sw a5,12(a0)` ieee80211_copy_eb_header, `sw a5,16(a0)`
ieee80211_output_process).
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "tools/rom-survey/rom_tables.json"
INIT = ROOT / "targets/esp32c3/baseline/main/rate_helpers/net80211_funcs_init.c"
ARCHIVE_STORES = {0: "cnx_node_is_existing", 4: "cnx_node_search", 8: "chm_is_at_home_channel",
                  12: "ieee80211_copy_eb_header", 16: "ieee80211_output_process"}


def table():
    return next(t for t in json.loads(TABLES.read_text())["tables"] if t["name"] == "net80211_funcs")


class Net80211FuncsSlots(unittest.TestCase):
    def test_offsets_match_the_archive_init_stores(self):
        slots = {int(s["offset"], 16): s["retail_target"] for s in table()["slots"]}
        for offset, name in ARCHIVE_STORES.items():
            self.assertEqual(slots.get(offset), name, f"net80211_funcs+{offset}")

    def test_no_macro_parameter_slot(self):
        self.assertNotIn("field", {s["field"] for s in table()["slots"]})

    def test_slots_follow_the_init_calls(self):
        calls = re.findall(r"^\s*SET_SLOT\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*;", INIT.read_text(), re.M)
        got = [(s["field"], s["retail_target"]) for s in sorted(table()["slots"], key=lambda s: int(s["offset"], 16))]
        self.assertEqual(got, calls)
        self.assertEqual([int(s["offset"], 16) for s in table()["slots"]], [4 * i for i in range(len(calls))])

    def test_generator_skips_the_macro_definition(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("generate_rom_tables", ROOT / "tools/rom-survey/generate_rom_tables.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        slots, _ = module.parse_net80211_funcs({})
        self.assertEqual(slots[0]["field"], "cnx_node_is_existing")
        self.assertEqual(slots[0]["offset"], "0x000")


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
