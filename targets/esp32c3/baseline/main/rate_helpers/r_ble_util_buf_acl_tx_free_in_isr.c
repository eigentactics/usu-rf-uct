/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_ble_util_buf_acl_tx_free_in_isr(uint32_t address)
{
    uint32_t index = ((address + UINT32_C(0xffff6400)) >> 10) & 0xffu;

    if (index > 11u) {
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
             r_plf_funcs_p[3])(index, address, "ble_util_buf.c", 432u);
    }

    uint8_t *env = p_ble_util_buf_env;
    if (index >= env[443]) {
        return ((uint32_t (*)(uint32_t, uint32_t))
                    r_ip_funcs_p[462])(0u, address);
    }

    ((void (*)(void))r_osi_funcs_p[5])();

    env = p_ble_util_buf_env;
    uint32_t a0 = ((uint32_t (*)(void *, void *))
                       r_modules_funcs_p[19])(env + 16, env + 8u * (index + 33u));

    /* The RV32 tail call leaves a0 as set by the module call. */
    return ((uint32_t (*)(uint32_t))r_osi_funcs_p[6])(a0);
}
