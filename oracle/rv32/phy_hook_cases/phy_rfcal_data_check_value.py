# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_rfcal_data_check_value(recovery_arg, data, check): with check != 0, counts
the calibration fields of the stored record that differ from phy_param; the IQ
fields are compared after decoding with get_iq_value(out, word, mode), which stores
two signed bytes (I, Q) through out.  The stub stored nothing, so both decodes were
the same stack bytes, and the record pointer (bufs[0] + 0x20, see
register_chipv7_phy_init_param.py) pointed into wave44's RET slots, so neighbouring
halfwords were equal: the strict sweep's '+'->'-' offset and +-1 index survivors.
Here the record lies in bufs[2] with distinct bytes, phy_param differs from it in
some fields and matches in others, and get_iq_value returns per-call (I, Q) pairs:
data and reference decodes alternate, equal or differing by small and large
corrections (IQ corrections are signed bytes).  Since phy-clamp, get_iq_value is modelled
(wave43_callbacks.iq_value_model: the real decode of the word each call passes, applied after
the hook entries), so the OUT lists below no longer reach the body; the decodes follow the
record and phy_param words."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena, data = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"][2] + 0x20
    for k in range(6):
        rec = bytes(((i * 53 + k * 29 + 7) & 0xff) for i in range(96))
        pp = bytearray(((i * 31 + k * 17 + 3) & 0xff) for i in range(844))
        iq_i = [((c * 7 + k) % 9) - 4 if (c + k) % 3 else 0 for c in range(14)]
        iq_q = [((c * 5 + 3 * k) % 31) - 15 for c in range(14)]
        if k == 0:
            iq_i, iq_q = [3] * 14, [-2] * 14      # every decode equal
        yield case((0x55, data, 1), [
            *ctx["phy_base"], (ctx["phy_param"], bytes(pp)), (data, rec), *rets(w43, k),
            *phy_hooks.writes(arena, [
                (phy_hooks.OUT, "get_iq_value", iq_i, phy_hooks.out_spec(0, 1, 0)),
                (phy_hooks.OUT, "get_iq_value", iq_q, phy_hooks.out_spec(0, 1, 1))], w43.CALLBACKS)])
    # phy-clamp (slot 256 is ROM abs and get_iq_value decodes its word for every target,
    # wave43_callbacks.iq_value_model): the reference decode pair after the two IQ loops
    # (record +76 against phy_param +384, mode 0) differed by more than 4 only under a constant
    # abs return.  These records and phy_param differ there by 22, 31, 0 and 5 in I.
    for k, (i_data, i_ref) in enumerate(((12, -10), (-16, 15), (3, 3), (7, 2))):
        rec = bytearray(((i * 53 + k * 29 + 7) & 0xff) for i in range(96))
        pp = bytearray(((i * 31 + k * 17 + 3) & 0xff) for i in range(844))
        rec[76:78] = (((i_data & 31) << 6) | (k * 9 & 63)).to_bytes(2, "little")
        pp[384:386] = (((i_ref & 31) << 6) | (k * 13 & 63)).to_bytes(2, "little")
        yield case((0x55, data, 1), [
            *ctx["phy_base"], (ctx["phy_param"], bytes(pp)), (data, bytes(rec)), *rets(w43, 0x20 + k)])
    for k in range(2):  # check == 0: recovery and copy-back path
        yield case((0x55 + k, data, 0), [*ctx["phy_base"], (data, bytes(range(96))), *rets(w43, k)])
