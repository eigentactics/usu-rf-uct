# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""aircount.after_unanswered: what the station sends after an RTS/BAR with no response on air."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("aircount", Path(__file__).resolve().parent / "power-trace" / "aircount.py")
aircount = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aircount)

STA, AP = "02:00:00:00:00:05", "02:43:33:4b:51:01"
RTS = (1, 11, AP, STA, False, None)
CTS = (1, 12, STA, None, False, None)
BAR = (1, 8, AP, STA, False, None)
BA = (1, 9, STA, AP, False, None)
DATA = (2, 8, AP, STA, False, 7)
ACK = (1, 13, STA, None, False, None)


class AfterUnanswered(unittest.TestCase):
    def run_frames(self, frames):
        return aircount.after_unanswered(frames, list(range(0, 100 * len(frames), 100)), STA, AP)

    def test_classifies_the_next_station_frame(self):
        frames = [RTS, CTS, DATA, ACK,        # answered: not counted
                  RTS, RTS, CTS, DATA,        # unanswered RTS, then the same RTS again (AP missed it)
                  RTS, DATA, ACK,             # unanswered RTS, then data (the monitor missed the CTS)
                  BAR, BAR, BA,               # unanswered BAR, retried
                  BAR, ACK, DATA,             # unanswered BAR, an AP frame between, then data
                  RTS]                        # capture ends
        result = self.run_frames(frames)
        self.assertEqual(result["rts_then_same"], 1)
        self.assertEqual(result["rts_then_data"], 1)
        self.assertEqual(result["bar_then_same"], 1)
        self.assertEqual(result["bar_then_data"], 1)
        self.assertEqual(result["rts_then_none"], 1)
        self.assertEqual(result["gap_us_p50"]["rts_then_same"], 100)
        self.assertEqual(result["gap_us_p50"]["bar_then_data"], 200)

    def test_all_answered_counts_nothing(self):
        self.assertEqual(self.run_frames([RTS, CTS, DATA, ACK, BAR, BA]), {"gap_us_p50": {}})


if __name__ == "__main__":
    unittest.main()
