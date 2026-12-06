# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""txpwr_backoff_test(): on channels 1, 6 and 11 measures the TX power backoff with
tx_pwr_backoff(phy_param + 0xf4, &status, phy_param[368] + 40, 0), retrying once when
the first result is non-zero or the status byte is not 1, and keeps the rounded mean of
the two results; it prints the three values.  tx_pwr_backoff never wrote `status` (a
stack byte) and phy_param was zero, so the retry test and the mean saw stack fill and
one constant.  These cases have tx_pwr_backoff return per-call results (small signed
dB*4 offsets, odd sums for the rounding) and write per-call status bytes (OUT), with
phy_param[368] set through an overlay (including a value that wraps the signed byte)."""
import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (results, status, b368) in enumerate((
            ([0, 0, 0], [1, 1, 1], 10),
            ([3, 4, 0, 5, 0xfffffff9, 0xfffffffe], [0, 0, 1, 2, 0, 0], 200),
            ([0, 6, 0, 0, 0], [2, 1, 1, 7, 1], 87),
            ([0xfffffffd, 0xfffffffc, 1, 2, 9, 0x7fff], [1, 1, 1, 1, 1, 1], 216))):
        param = bytearray((0x29 + 3 * i + k) & 0xff for i in range(844))
        param[368] = b368
        _, memory = case((), [*ctx["phy_base"], *rets(w52, k),
                              *phy_hooks.writes(arena, [
                                  (phy_hooks.RET, "tx_pwr_backoff", results),
                                  (phy_hooks.OUT, "tx_pwr_backoff", status, phy_hooks.out_spec(1, 1))],
                                  w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield (), memory
