# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import runpy
import sys
import unittest
from pathlib import Path


import syspath_guard

QUEUE = Path(__file__).parent / "rv32-capacity" / "queue.py"
with syspath_guard.rv32_capacity():
    reviewed_target_pairs = runpy.run_path(str(QUEUE), run_name="queue_test")["reviewed_target_pairs"]


class ReviewedTargetPairsTests(unittest.TestCase):
    def test_exact_clone_and_member_local_source_names(self):
        reviewed = {
            "plain": {"member": "plain.o", "source": "helpers/plain.c"},
            "trcResumeAmpdu.constprop.0": {
                "member": "trc.o",
                "source": "helpers/trcResumeAmpdu.c",
            },
            "offchan_in_progress@lmac.o": {
                "member": "lmac.o",
                "source": "helpers/lmac_offchan_in_progress.c",
            },
        }

        pairs = reviewed_target_pairs(reviewed)

        self.assertIn(("plain", "plain.o"), pairs)
        self.assertIn(("trcResumeAmpdu", "trc.o"), pairs)
        self.assertIn(("trcResumeAmpdu.constprop.0", "trc.o"), pairs)
        self.assertIn(("lmac_offchan_in_progress", "lmac.o"), pairs)

    def test_member_qualification_prevents_cross_body_match(self):
        pairs = reviewed_target_pairs({
            "offchan_in_progress@lmac.o": {
                "member": "lmac.o",
                "source": "helpers/lmac_offchan_in_progress.c",
            },
        })

        self.assertNotIn(("lmac_offchan_in_progress", "wl_offchan.o"), pairs)
        self.assertNotIn(("offchan_in_progress", "wl_offchan.o"), pairs)


if __name__ == "__main__":
    unittest.main()
