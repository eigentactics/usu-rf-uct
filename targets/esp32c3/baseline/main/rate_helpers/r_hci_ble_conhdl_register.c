/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t hci_env[];

typedef void *(*config_getter_t)(void *);
typedef uint32_t (*range_assert_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*state_assert_t)(uint32_t, const char *, uint32_t);

uint32_t r_hci_ble_conhdl_register(void *arg)
{
    static const char file[] = "hci.c";
    const uint32_t handle = (uint32_t)(uintptr_t)arg;
    void **funcs = r_plf_funcs_p;

    /* Carry the incoming a0 through each getter call, as in the RV32 code. */
    void *config = ((config_getter_t)funcs[14])(arg);
    uint32_t result = (uint32_t)(uintptr_t)config;
    uint32_t limit = ((const uint8_t *)config)[13];

    if (handle >= limit) {
        funcs = r_plf_funcs_p;
        range_assert_t range_assert = (range_assert_t)funcs[3];
        config = ((config_getter_t)funcs[14])(config);
        limit = ((const uint8_t *)config)[13];
        result = range_assert(handle, limit, file, 1260);
    }

    uint8_t *entry = hci_env + 24u + handle;
    if (*entry != 0) {
        funcs = r_plf_funcs_p;
        result = ((state_assert_t)funcs[2])(0, file, 1261);
    }

    *entry = 1;
    return result;
}
