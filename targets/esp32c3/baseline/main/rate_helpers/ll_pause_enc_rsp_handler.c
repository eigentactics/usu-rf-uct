/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_ll_pause_enc_rsp_handler(void *, uint32_t, uint32_t);

typedef const unsigned char *(*pause_enc_lookup_fn)(void *, uint32_t, uint32_t);

uint32_t ll_pause_enc_rsp_handler(void *arg0, uint32_t arg1, uint32_t arg2)
{
    pause_enc_lookup_fn lookup = (pause_enc_lookup_fn)r_plf_funcs_p[60];
    const unsigned char *entry = lookup(arg0, arg1, arg2);

    if (entry[32] == 0)
        return 36u;

    return f_ll_pause_enc_rsp_handler(arg0, arg1, arg2);
}
