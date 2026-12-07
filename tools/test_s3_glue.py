# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: our ESP32-S3 MAC passes and uses arguments and results as retail S3 does (targets/esp32s3/glue).

Runs on the committed signatures, with no SDK. The ratchet: every finding is either verified noise (`allow`,
with its reason) or an open known defect; a new finding fails, and so does a known defect or allow entry
that is no longer found, until it is removed from glue-allow.json. Tier 2 regenerates both signatures from
the pinned archives and our sources and fails if they differ (tools/check-s3-glue.sh).

The controls keep the check from going vacuous: the unfixed pm_process_tim (D1), pm_on_data_tx (D4) and
pm_update_by_connectionless_status (D2), frozen from builds before their fixes, must each fail it, and
dropping one argument word from a passing wrapper must fail it too.
"""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLUE = ROOT / "targets/esp32s3/glue"
sys.path.insert(0, str(GLUE))
import s3_glue  # noqa: E402

RETAIL = json.loads(s3_glue.RETAIL_SIG.read_text())
OURS = json.loads(s3_glue.OURS_SIG.read_text())
CONTROLS = json.loads((GLUE / "controls.json").read_text())
ALLOW, KNOWN, VARIADIC = s3_glue.load_allow()


def found(ours=OURS):
    return s3_glue.findings(RETAIL, ours, VARIADIC)


def with_functions(**functions):
    ours = copy.deepcopy(OURS)
    ours["functions"].update(copy.deepcopy(functions))
    return ours


class S3Glue(unittest.TestCase):
    def test_the_committed_signatures_pass_the_ratchet(self):
        v = s3_glue.verdict(RETAIL, OURS, ALLOW, KNOWN, VARIADIC)
        self.assertEqual(v["new"], [], "new port-glue findings: fix them, or verify and allow them with a reason")
        self.assertEqual(v["fixed"], [], "known defects no longer found: remove them from glue-allow.json")
        self.assertEqual(v["unneeded_allow"], [], "allow entries no longer found: remove them")

    def test_every_entry_has_a_reason_and_every_known_defect_an_id(self):
        for table in (ALLOW, KNOWN, VARIADIC):
            for key, why in table.items():
                self.assertGreater(len(why), 40, key)
        for key, why in KNOWN.items():
            self.assertRegex(why, r"^(D\d|L\d|S\d)\b", key)

    def test_the_retail_signature_names_the_pinned_archives(self):
        pins = s3_glue.pinned()
        self.assertEqual(set(RETAIL["archives_sha256"]), set(s3_glue.RETAIL_ARCHIVES))
        for path, digest in RETAIL["archives_sha256"].items():
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            if path in pins:
                self.assertEqual(digest, pins[path], path)

    def test_the_signatures_hold_interface_facts_only(self):
        """No code, bytes, addresses or listings: names, register indices, booleans."""
        name = re.compile(r"^[A-Za-z_][\w.$]*$")
        for f, r in RETAIL["functions"].items():
            self.assertRegex(f, name)
            self.assertLessEqual(set(r), {"in", "ret", "callees", "sem", "local", "jump_table"}, f)
            self.assertTrue(set(r["in"]) <= set(range(6)))
            self.assertTrue(all(name.match(g) for g in r["callees"] + r["sem"]), f)
        for f, r in OURS["functions"].items():
            self.assertLessEqual(set(r), {"in", "ret", "sites", "jump_table"}, f)
            for g, sup, sem in r["sites"]:
                self.assertRegex(g, name)
                self.assertTrue(set(sup) <= set(range(6)) and isinstance(sem, bool))
        self.assertEqual(set(OURS) - {"functions"}, {"what", "sources_sha256"})

    def test_the_source_binding_covers_tracked_files_only(self):
        """The generated retail data (git-ignored, rewritten by tier 2's regen-data.py) never enters the hash."""
        generated = (s3_glue.REPO / s3_glue.GENERATED).resolve()
        self.assertFalse([p for p in s3_glue.mac_sources() if p.resolve().is_relative_to(generated)])

    # -------------------------------------------------------------------------------------- controls

    def test_control_d1_unfixed_pm_process_tim_fails_livein(self):
        ours = with_functions(**{f: CONTROLS[f] for f in ("pm_process_tim", "pm_process_tim_impl")})
        self.assertIn("livein:pm_process_tim:a3", found(ours))

    def test_control_d4_pm_on_data_tx_fails_supply(self):
        ours = with_functions(pm_on_data_tx=CONTROLS["pm_on_data_tx"])
        self.assertIn("supply:pm_on_data_tx:pm_tx_data_process:a2", found(ours))
        self.assertIn("supply:pm_on_data_tx:pm_tx_data_process:a3", found(ours))

    def test_control_d2_connectionless_status_fails_result(self):
        ours = with_functions(**{f: CONTROLS[f] for f in ("pm_update_by_connectionless_status", "raw_osi_call")})
        got = found(ours)
        self.assertIn("result:pm_update_by_connectionless_status:pm_get_connectionless_status:dropped", got)
        self.assertIn("callees:pm_update_by_connectionless_status:pm_wake_up:missing", got)

    def test_mutation_control_dropping_a_word_from_a_passing_wrapper_fails(self):
        """pm_rx_beacon_process forwards (a2, a3) to its body and passes today; drop either word and it must fail."""
        good = OURS["functions"]["pm_rx_beacon_process"]
        self.assertEqual(RETAIL["functions"]["pm_rx_beacon_process"]["in"], [0, 1])
        self.assertFalse({k for k in found() if ":pm_rx_beacon_process:" in k})
        site = next(i for i, (g, sup, _) in enumerate(good["sites"]) if sup == [0, 1])
        callee = good["sites"][site][0]
        bad = copy.deepcopy(good)
        bad["sites"][site][1] = [0]
        self.assertIn(f"supply:pm_rx_beacon_process:{callee}:a3", found(with_functions(pm_rx_beacon_process=bad)))
        bad = copy.deepcopy(good)
        bad["in"] = [0]
        self.assertIn("livein:pm_rx_beacon_process:a3", found(with_functions(pm_rx_beacon_process=bad)))

    def test_mutation_control_a_dropped_result_fails(self):
        """A caller that stops computing on a result retail computes on must fail."""
        for f, r in sorted(OURS["functions"].items()):
            callees = [g for g, _, _ in r["sites"]]
            sems = [i for i, (g, _, sem) in enumerate(r["sites"])
                    if sem and callees.count(g) == 1 and g in RETAIL["functions"].get(f, {}).get("sem", ())]
            if len(sems) == 1 and f in RETAIL["functions"]:
                break
        bad = copy.deepcopy(r)
        g = bad["sites"][sems[0]][0]
        bad["sites"][sems[0]][2] = False
        self.assertIn(f"result:{f}:{g}:dropped", found(with_functions(**{f: bad})))


if __name__ == "__main__":
    unittest.main()
