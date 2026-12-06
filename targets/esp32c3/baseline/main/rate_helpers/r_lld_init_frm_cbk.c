/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*assert_cb_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*eof_cb_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*frame_cb_t)(uint32_t, uint32_t);

uint32_t r_lld_init_frm_cbk(uint32_t timestamp, uint32_t activity,
                           uint32_t reason)
{
    static const char source_file[] = "lld_init.c";

    if (activity > 1u) {
        ((assert_cb_t)r_plf_funcs_p[12 / 4])(
            activity, reason, source_file, 1354u);
    }

    switch (reason) {
    case 0:
    case 1:
        return ((eof_cb_t)r_ip_funcs_p[1124 / 4])(
            (uint8_t)activity, timestamp, reason);
    case 2:
        return ((frame_cb_t)r_ip_funcs_p[1140 / 4])(
            (uint8_t)activity, reason);
    case 4:
        return ((frame_cb_t)r_ip_funcs_p[1128 / 4])(
            (uint8_t)activity, reason);
    default:
        return ((assert_cb_t)r_plf_funcs_p[12 / 4])(
            activity, reason, source_file, 1377u);
    }
}
