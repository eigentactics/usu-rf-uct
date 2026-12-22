# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ram2_rfpll_cap_correct(log, use_saved): in-domain cases for the trial loop's status arms
(phy-sweep, 2026-12-22).

Its only default-build caller, ram2_rfpll_cap_track, passes use_saved (a1) = 1
(oracle/rv32/phy_caller_args.json); log (a0) is passed through and unconstrained. With
use_saved = 1 and the saved-cap flag phy_param+801 set, retail leaves the trial loop at its
first test (0x8e), so the loop's status arms run in domain only with byte 801 clear.

The family cases (targets.py) put every sequence whose first two PLL status values reach
0xc6's taken arm (initial status 1, status after the first trial non-zero) or 0xd4's
not-taken arm (initial status 0, status 2 after the first trial) on byte 801 = 1, and pass
use_saved = 1 only with one cap pair, so after screen (ii) both arms were reached only by
labelled cases (use_saved = 0). These cases run those sequences with use_saved = 1 and
byte 801 clear. Clear is the normal entry state: the caller clears byte 801 itself (its store
at ram2_rfpll_cap_track +0x54, a few calls before the call at +0x70; review 84).

The PLL status is bits 3:2 of the g_phyFuns slot-428 read (the STATUS_SEQ model of
wave43_callbacks, any 2-bit value) and the cap reads lie within 9 bits. g_phyFuns slot 40 is
modelled as the ROM clamp it is (wave43_callbacks.CLAMP_MODEL_TARGETS; review 84 found the
constant returns of an earlier version of these cases outside what the clamp can return)."""
from struct import pack


def cases(ctx):
    w43, case, phy_param = ctx["w43"], ctx["case"], ctx["phy_param"]
    seqs = (
        (1, 1, 1),           # 0xc6 taken: status 1, then 1 after the +2 trial
        (1, 3, 0, 0),        # 0xc6 taken, then a late transition
        (1, 2, 2, 0),        # 0xc6 taken with status 2
        (0, 2, 0),           # 0xd4 not taken: status 0 -> 2 (the -6 step)
        (0, 2, 3),           # 0xd4 not taken, post-correction status non-zero
        (0, 1, 2, 0),        # 0xd4 taken first, then not taken
    )
    caps = (0x100, 0x10, 0x1ff)
    for si, seq in enumerate(seqs):
        for ci, cap_raw in enumerate(caps):
            pp_bytes = bytearray(844)
            pp_bytes[801] = 0
            pp_bytes[802:804] = pack("<H", 0x1234 + si)
            rets = {cb: 0 for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))}
            rets["rom2_read_pll_cap"] = cap_raw
            rets["phyfun_slot_428"] = (seq[0] << 2) | 0x3
            yield case(((si + ci) & 1, 1), [
                *ctx["phy_base"],
                (phy_param, bytes(pp_bytes)),
                *[(w43.RET_MAP[cb], pack("<I", v & 0xffffffff)) for cb, v in rets.items()],
                (w43.STATUS_SEQ, pack("<II", 0, len(seq))
                 + b"".join(pack("<I", (st << 2) | (0x3 if k & 1 else 0x30)) for k, st in enumerate(seq))),
            ])
