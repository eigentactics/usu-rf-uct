/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;

uint32_t r_ble_util_buf_set_rx_buf_nb(uint32_t nb)
{
    uint32_t result = nb;

    if (nb > 9u) {
        typedef uint32_t (*platform_fn_t)(uint32_t, const char *, uint32_t);
        platform_fn_t platform_fn = (platform_fn_t)r_plf_funcs_p[2];
        result = platform_fn(0u, "ble_util_buf.c", 205u);
    }

    ((unsigned char *)p_ble_util_buf_env)[442] = (unsigned char)nb;
    return result;
}
