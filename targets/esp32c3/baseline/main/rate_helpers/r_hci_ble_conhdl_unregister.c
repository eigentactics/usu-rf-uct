/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t hci_env[];

typedef uint32_t (*config_call_t)(uint32_t);
typedef uint32_t (*range_call_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*assert_call_t)(uint32_t, const char *, uint32_t);

uint32_t r_hci_ble_conhdl_unregister(void *arg)
{
    static const char source[] = "hci.c";
    uint32_t handle = (uint32_t)(uintptr_t)arg;
    uint32_t result = ((config_call_t)r_plf_funcs_p[14])(handle);
    uint8_t limit = *(const uint8_t *)((uintptr_t)result + 13u);

    if (handle >= limit) {
        void **table = r_plf_funcs_p;
        range_call_t report_range = (range_call_t)table[3];
        result = ((config_call_t)table[14])(result);
        limit = *(const uint8_t *)((uintptr_t)result + 13u);
        result = report_range(handle, limit, source, 1269u);
    }

    uint8_t *entry = hci_env + 24u + handle;
    if (*entry == 0u)
        result = ((assert_call_t)r_plf_funcs_p[2])(0u, source, 1270u);

    *entry = 0u;
    return result;
}
