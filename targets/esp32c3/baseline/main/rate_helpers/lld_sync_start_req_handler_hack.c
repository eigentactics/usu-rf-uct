/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_lld_sync_start_req_handler(uint32_t, uint32_t,
                                             uint32_t, uint32_t);

uint32_t lld_sync_start_req_handler_hack(uint32_t arg0, uint32_t arg1,
                                        uint32_t arg2, uint32_t arg3)
{
    typedef const uint8_t *(*lookup_fn)(uint32_t, uint32_t,
                                        uint32_t, uint32_t);

    lookup_fn lookup = (lookup_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *entry = lookup(arg0, arg1, arg2, arg3);

    if (entry[24] == 0)
        return 0;

    return f_lld_sync_start_req_handler(arg0, arg1, arg2, arg3);
}
