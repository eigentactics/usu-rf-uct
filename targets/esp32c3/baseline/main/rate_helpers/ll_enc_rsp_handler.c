/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_ll_enc_rsp_handler(void *, uint32_t, uint32_t);

typedef const uint8_t *(*plf_lookup_fn)(void *, uint32_t, uint32_t);

uint32_t ll_enc_rsp_handler(void *arg0, uint32_t arg1, uint32_t arg2)
{
    /* Offset 240 is slot 60 in the RV32 ILP32 platform table. */
    plf_lookup_fn lookup = (plf_lookup_fn)r_plf_funcs_p[60];
    const uint8_t *result = lookup(arg0, arg1, arg2);

    if (result[32] == 0)
        return 36u;

    return f_ll_enc_rsp_handler(arg0, arg1, arg2);
}
