/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*reg_call_t)(uint32_t);
typedef uint32_t (*list_call_t)(void *, void *);
typedef uint32_t (*assert_call_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_ble_util_buf_llcp_tx_free(uint32_t buffer)
{
    uint32_t index = (uint8_t)((buffer - UINT32_C(0x1c00)) / UINT32_C(27));
    uint32_t a0 = buffer;

    if (index > 19u) {
        a0 = ((assert_call_t)r_plf_funcs_p[3])(
            index, buffer, "ble_util_buf.c", 235u);
    }

    /* Track the value in a0 across the indirect calls. */
    (void)((reg_call_t)r_osi_funcs_p[5])(a0);

    void *env = p_ble_util_buf_env;
    void *node = (void *)((uintptr_t)env + (index + 4u) * 8u);
    a0 = ((list_call_t)r_modules_funcs_p[17])(env, node);

    return ((reg_call_t)r_osi_funcs_p[6])(a0);
}
