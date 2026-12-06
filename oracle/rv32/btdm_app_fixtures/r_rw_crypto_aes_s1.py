# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_rw_crypto_aes_s1 (aes_s1.o, libbtdm_app.a). Bug C6-5 (coord-6, #1403).

Retail forwards entry registers to r_modules_funcs_p[199] = r_aes_alloc(size, continue_cb, res_cb, src_info);
the C declared too few parameters, so it matched only while the compiler left the entry
registers untouched (the C4-3 shape, evidence/c6-5/README.md).

   e: mv s1,a1 ; 1c: mv s0,a0          ; entry a0/a1 kept for the second call
  10: lw a4,796(a5)  ; r_modules_funcs_p[199]
  14: lw a1,832(a5)  ; continue_cb = r_modules_funcs_p[208]
  1e: li a0,52
  22: jalr a4        ; a2, a3 = entry a2 (res_cb), a3 (src_info), unchanged

The generic and searched cases leave the forwarded registers at the harness's per-case
fill. These cases put in-domain values there (a0 = key, a1 = r (arena buffers), a2 = result callback (a ROM code address, passed
through as a value), a3 = source info): key/r in the argument buffers, result callback, src_info 0x0105.
They reuse the first generic case's memory and add no observation, so the earlier cases'
streams are unchanged; the slot's record already carries the registers the routine reads
(btdm_live_args.json)."""

ARGS = [(4204544, 4204928, 1073746372, 261)]


def cases(base):
    for args in ARGS:
        yield args, base[0][1]
