# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Controls for the audit A-1222-full screens (oracle/rv32/caller_domain.py, the wave48 result sets
esp_wifi_ipc_internal / mt_get_peer / pp_register_tx_cb / mt_fp_16 / mt_fp_20 and CALL_RETURNS).

Over each body's full graded case stream (targets.cases):
- no unlabelled case keeps the value the audit found out of domain (NULL mt_send destination, an
  mt_set_lmk AES result other than 0/-1, esp_wifi_ipc_internal 7, mt_get_peer 1 or 0x3066 for
  esp_now_set_peer_rate_config, GCMP algorithm 9, a TX word1
  TID/AC pair no writer stores, fill-pattern WAPI pairwise/group words, a parser
  result 0 on an IE the parser rejects);
- the NULL crypto-table AES slot case of mt_copy_peer stays unlabelled (in domain through an aborted
  esp_wifi_init wait: CONSTRUCTION-espnow-crypto-aborted-init.md);
- the in-domain twins exist unlabelled (ipc 0x101, mt_get_peer 0x3069, the three WAPI value pairs, the
  minimal WAPI IE, a CCMP key at hardware entry 5);
- mutation: with caller_domain.RULES emptied, the NULL-destination mt_send case is unlabelled again,
  and without CALL_RETURNS the esp_now_set_peer_rate_config twins carry 0x3066 (an impossible code).
Needs uv and Unicorn (the fixture modules import it)."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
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
sys.path.insert(0, str(here.parents[1] / "tools" / "leaf-campaign"))
from cases import case, IC, NVS
import targets as T, domain_label, caller_domain as C, wave47_callbacks as W47, wave48_callbacks as W48
A = 0x400000

def u32(m, a):
    o = a - A
    return int.from_bytes(bytes(m[o:o + 4]), "little") if 0 <= o <= len(m) - 4 else None

def stream(name):
    return [(a, m, domain_label.reason_of(m)) for a, m in T.cases(name, A, NVS, IC, case)]

out = {}
s = stream("mt_send")
out["mt_send_null_free"] = [a[0] for a, m, r in s if not r].count(0) == 0
s = stream("mt_set_lmk")
out["lmk_aes_free"] = all(u32(m, W48.RET_MAP["mt_fp_16"]) in (0, 0xffffffff) for a, m, r in s if not r)
s = stream("esp_now_init")
ipc = [u32(m, W48.RET_MAP["esp_wifi_ipc_internal"]) for a, m, r in s if not r]
out["ipc"] = [7 not in ipc, 0x101 in ipc]
s = stream("esp_now_set_peer_rate_config")
gp = [u32(m, W48.RET_MAP["mt_get_peer"]) for a, m, r in s if not r]
out["get_peer"] = [all(v >> 16 in W48.MODEL_TAGS or v in (0, 0x3069) for v in gp), 0x3069 in gp]
s = stream("hal_crypto_set_key_entry")
out["gcmp"] = [all(m[a[3] + 1 - A] != 9 for a, m, r in s if not r),
               any(a[0] == 5 and m[a[3] + 1 - A] == 3 for a, m, r in s if not r)]
s = stream("wapi_supplicant_key_neg_complete")
pairs = [(u32(m, a[0] + 372), u32(m, a[0] + 376)) for a, m, r in s if not r]
out["neg"] = [all(p in C.WAPI_PAIRWISE and g in C.WAPI_GROUP for p, g in pairs),
              all(x in pairs for x in ((0, 1024), (1025, 1024), (1024, 0)))]
s = stream("wapi_parse_wapi_ie")
ok = [a for a, m, r in s if not r and u32(m, W47.RET_MAP["wapi_sm_parse_wapi_ie"]) == 0]
out["parse"] = [len(ok) >= 2, all(a[1] == 4 for a in ok)]
s = stream("lmacSetTxFrame")
out["word1"] = [all(m[0x1304] in C.TX_WORD1_OK for a, m, r in s if not r),
                sum(1 for a, m, r in s if not r and m[0x1304] in (0x20, 0x31)) >= 3]
s = stream("mt_copy_peer")
out["crypto"] = any(u32(m, A + 0x37c0 + 20) == 0 for a, m, r in s if not r)
# Mutations.
C.RULES.pop("mt_send")
out["mut_rules"] = [a[0] for a, m, r in stream("mt_send") if not r].count(0) > 0
W48.CALL_RETURNS.clear()
gp = [u32(m, W48.RET_MAP["mt_get_peer"]) for a, m, r in stream("esp_now_set_peer_rate_config") if not r]
out["mut_call_returns"] = 0x3066 in gp
print(json.dumps(out))
"""


class CallerDomainScreens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        res = subprocess.run([*UV, "python", "-B", "-c", CHECK, str(RV)], capture_output=True, text=True,
                             cwd=ROOT, timeout=900)
        if res.returncode:
            raise AssertionError(res.stderr[-3000:])
        cls.out = json.loads(res.stdout.strip().splitlines()[-1])

    def test_out_of_domain_values_are_labelled(self):
        self.assertTrue(self.out["mt_send_null_free"])
        self.assertTrue(self.out["lmk_aes_free"])
        self.assertTrue(self.out["ipc"][0])
        self.assertTrue(self.out["get_peer"][0])
        self.assertTrue(self.out["gcmp"][0])
        self.assertTrue(self.out["neg"][0])
        self.assertTrue(self.out["parse"][1])
        self.assertTrue(self.out["word1"][0])
        self.assertTrue(self.out["crypto"])

    def test_in_domain_twins_exist(self):
        self.assertTrue(self.out["ipc"][1])
        self.assertTrue(self.out["get_peer"][1])
        self.assertTrue(self.out["gcmp"][1])
        self.assertTrue(self.out["neg"][1])
        self.assertTrue(self.out["parse"][0])
        self.assertTrue(self.out["word1"][1])

    def test_mutations_are_caught(self):
        self.assertTrue(self.out["mut_rules"], "without the rule the NULL destination case is unlabelled")
        self.assertTrue(self.out["mut_call_returns"], "without CALL_RETURNS the twin picks 0x3066")


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
