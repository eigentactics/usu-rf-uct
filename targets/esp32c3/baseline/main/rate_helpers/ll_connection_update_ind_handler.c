/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;

uint32_t ll_connection_update_ind_handler(void)
{
    typedef void (*platform_callback_t)(uint32_t, uint32_t,
                                        const char *, uint32_t);
    platform_callback_t callback;
    static const char source_file[] = "llc_con_upd.c";

    /* On RV32 ILP32, table slot 3 is at byte offset 12. */
    memcpy(&callback, &r_plf_funcs_p[3], sizeof callback);
    callback(0, 0, source_file, 1279);
    return 0;
}
