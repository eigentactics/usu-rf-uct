# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""oracle/rv32/regdomain_model.py matches ESP-IDF v6.1.1's 2.4 GHz-only regulatory table, and its
country_info follows the retail ieee80211_regdomain_get_country_info rules (hook value audit)."""
import os
import re
import sys
import unittest
from pathlib import Path

import _needs

_needs.guard_module(__name__)

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "oracle/rv32"))
import regdomain_model  # noqa: E402
sys.path.pop(0)


class Rules(unittest.TestCase):
    def test_us_is_fcc_1_to_11_at_30_dbm(self):
        ret, info, end = regdomain_model.country_info(b"US ", bytes(6))
        self.assertEqual((ret, info[:6], end), (0, b"US \x01\x0b\x1e", 11))

    def test_unknown_code_writes_nothing(self):
        before = bytes(range(6))
        self.assertEqual(regdomain_model.country_info(b"ZZ ", before), (0xFFFFFFFF, before, None))

    def test_start_kept_and_count_accumulates(self):
        # Two rules (1..13, 14): start stays 1, the channel count adds both rules, max is the last end.
        two = [cc for cc, rules in regdomain_model.COUNTRIES.items() if len(rules) == 2]
        self.assertTrue(two)
        ret, info, end = regdomain_model.country_info(two[0].encode() + b" ", bytes(6))
        rules = regdomain_model.COUNTRIES[two[0]]
        self.assertEqual(info[3], rules[0][0])
        self.assertEqual(info[4], sum(e + 1 - s for s, e, _ in rules))
        self.assertEqual(end, rules[-1][1])


class AgainstEspIdf(unittest.TestCase):
    def test_table_matches_the_regulatory_source(self):
        src = (Path(os.environ["IDF_PATH"]) / "components/esp_wifi/regulatory/esp_wifi_regulatory.c").read_text()
        sec = src[src.index("#else\ntypedef enum"):src.index("#endif // CONFIG_SOC_WIFI_SUPPORT_5G")]
        table = re.findall(r'\{"(..)", ESP_WIFI_REGULATORY_TYPE_(\w+)\}', sec)
        data = sec[sec.index("regulatory_data[]"):]
        prof = {}
        for name, count, body in re.findall(r"/\* ESP_WIFI_REGULATORY_TYPE_(\w+) \*/\s*\{\s*(\d+),[^{]*\{(.*?)\}\s*\}",
                                            data, re.S):
            rules = re.findall(r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\}", body)
            self.assertEqual(len(rules), int(count), name)
            prof[name] = tuple((int(a), int(b), int(d)) for a, b, c, d, e, f in rules)
        # Fail closed: every country row and every profile must parse (183 countries plus the "##"
        # sentinel, 20 profiles).
        self.assertEqual(table[-1], ("##", "MAX"))
        table = table[:-1]
        self.assertEqual(len(table), 183)
        self.assertEqual(len({cc for cc, _ in table}), 183)
        self.assertEqual(len(prof), 20)
        self.assertEqual({t for _, t in table} - set(prof), set())
        expected = {cc: prof[t] for cc, t in table}
        self.assertEqual(regdomain_model.COUNTRIES, expected)


_needs.apply(globals())
