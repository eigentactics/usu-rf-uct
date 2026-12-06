/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;

uint32_t r_ble_util_buf_set_rx_buf_size(uint32_t size)
{
    uint32_t result = size;

    if (size > 272u) {
        typedef uint32_t (*platform_assert_fn)(uint32_t, const char *, uint32_t);
        platform_assert_fn report = (platform_assert_fn)r_plf_funcs_p[2];
        result = report(0u, "ble_util_buf.c", 211u);
    }

    *(volatile uint16_t *)((unsigned char *)p_ble_util_buf_env + 440u) =
        (uint16_t)size;
    return result;
}
