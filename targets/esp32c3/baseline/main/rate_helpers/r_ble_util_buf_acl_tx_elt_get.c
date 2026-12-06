/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;

uint32_t r_ble_util_buf_acl_tx_elt_get(uint32_t address)
{
    uint32_t index = ((address - 0x9c00u) >> 10) & 0xffu;

    if (index > 11u) {
        typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
        ((assert_fn)r_plf_funcs_p[3])(index, address, "ble_util_buf.c", 394u);
    }

    return (uint32_t)(uintptr_t)p_ble_util_buf_env + (index + 33u) * 8u;
}
