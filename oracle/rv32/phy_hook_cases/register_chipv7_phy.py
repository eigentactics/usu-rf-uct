# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""register_chipv7_phy(init_data, cal_data, cal_mode) with phy_param byte 229 (the
"already initialised" flag) clear, so the init and calibration path runs.  The
generic cases set phy_param from a fill byte, so the flag was clear only on two
cases, neither with cal_mode == 1.  Cases: init_data NULL (retail substitutes its
built-in default table at sp+96, 0x90) or a buffer; cal_mode PHY_RF_CAL_PARTIAL 0,
NONE 1, FULL 2 (esp_phy_calibration_mode_t); phy_rfcal_data_check reporting valid
(0) or invalid stored calibration data, and phy_rfcal_data_check_value either way.

Recovery-path flags (phy-power-01): with cal_mode NONE and valid stored data retail
restores the calibration and clears bits 5, 9 and 16 of phy_param+288 (0xd2..0xde,
mask 0xfffefddf); bits 5 and 20 of what is left choose get_temp_init's arguments.
The first cases held only 0x220 or 0x00100220 there, so a wrong mask on any other bit
(0xfffefdde, clearing bit 0 as well, survived the strict sweep) went unseen.  The
added cases hold every bit set, a sparse pattern and the single bits beside the
cleared ones, as phy_param+288 holds whatever flags the previous run left.

0xa2 (flag set between the two reads at 0x8c and 0x9e) stays one way and is excused in
verify.py's assert_hangs as not reached. It is not proven infeasible: review 65
(2026-12-21) rejected the single-threaded proof, since an application call to the public,
unlocked esp_phy_load_cal_and_init() can race the stack's esp_phy_enable() and set the
flag inside the window (evidence/c3-snowball-08/libphy/REVIEW-65.md).

0xa2 witness (phy-sweep, 2026-12-22): the last cases model review 65's schedule. Task A is
inside register_chipv7_phy_init_param (the call between the reads at 0x88 and 0x9e) when an
application task's esp_phy_load_cal_and_init() runs register_chipv7_phy to completion,
whose last store sets byte 229. A phy_hooks OUT entry on register_chipv7_phy_init_param stores
1 into byte 229 during that call (addressed from the init_data buffer argument, which lies
below phy_param in the arena), so the re-read at 0x9e finds the flag set and 0xa2 takes its
other arm. The racing task's other phy_param stores are not modelled: phy_param's other
bytes are fixture fill, unconstrained in domain (PHY-namespace ruling, 2026-12-18)."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    init, cal = bufs[2] + 0x20, bufs[1] + 0x20  # (written when bufs[0] overlapped wave44 RET slots; see targets.phy_bufs)
    k = 0
    for init_data in (0, init):
        for mode in (0, 1, 2):
            for check in (0, 1):
                for check_value in (0, 1):
                    k += 1
                    yield case((init_data, cal, mode), [
                        *ctx["phy_base"],
                        (ctx["phy_param"] + 288, (0x00100020 * (k & 1) | 0x220).to_bytes(4, "little")),
                        *rets(w43, 0x10 + k, phy_rfcal_data_check=check,
                              phy_rfcal_data_check_value=check_value)])
    # Appended last so the earlier case indices are unchanged.
    for init_data in (0, init):
        for flags in (0xffffffff, 0x80010221, 0x00020411, 0x5aa5c3e1):
            for mode, check in ((1, 0), (1, 1), (0, 0)):
                k += 1
                yield case((init_data, cal, mode), [
                    *ctx["phy_base"],
                    (ctx["phy_param"] + 288, flags.to_bytes(4, "little")),
                    *rets(w43, 0x10 + k, phy_rfcal_data_check=check,
                          phy_rfcal_data_check_value=k & 1)])
    # 0xa2 witnesses (appended last): the flag is set by the racing task during the init call.
    flag_off = ctx["phy_param"] + 229 - init
    assert 0 < flag_off < 0x10000
    for mode, check in ((0, 0), (1, 0), (1, 1), (2, 1)):
        k += 1
        yield case((init, cal, mode), [
            *ctx["phy_base"],
            (ctx["phy_param"] + 288, (0x00100020 * (k & 1) | 0x220).to_bytes(4, "little")),
            *rets(w43, 0x10 + k, phy_rfcal_data_check=check, phy_rfcal_data_check_value=k & 1),
            *phy_hooks.writes(ctx["arena"], [(phy_hooks.OUT, "register_chipv7_phy_init_param", [1],
                                              0 | 1 << 8 | flag_off << 16)], w43.CALLBACKS)])
