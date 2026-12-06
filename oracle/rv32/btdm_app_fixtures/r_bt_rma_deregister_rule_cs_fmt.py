# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_bt_rma_deregister_rule_cs_fmt (rf_multi_antena.o, libbtdm_app.a). Bug C6-5 (coord-6, #1403).

Retail forwards entry registers to r_modules_funcs_p[131] = r_rf_util_cs_fmt_convert(cs_fmt);
the C declared too few parameters, so it matched only while the compiler left the entry
registers untouched (the C4-3 shape, evidence/c6-5/README.md).

   c: lw a5,524(a5)  ; r_modules_funcs_p[131]
  14: jalr a5        ; a0 = entry a0 (cs_fmt), unchanged

The generic and searched cases leave the forwarded registers at the harness's per-case
fill. These cases put in-domain values there (a0 = channel-selection format code): formats 3 and 5.
They reuse the first generic case's memory and add no observation, so the earlier cases'
streams are unchanged; the slot's record already carries the registers the routine reads
(btdm_live_args.json)."""

ARGS = [(3,), (5,)]


def cases(base):
    for args in ARGS:
        yield args, base[0][1]
