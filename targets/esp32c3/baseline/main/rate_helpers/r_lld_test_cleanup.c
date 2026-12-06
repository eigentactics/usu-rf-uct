/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef void (*test_callback_t)(uint32_t);
typedef uint32_t (*cleanup_callback_t)(void *);

uint32_t r_lld_test_cleanup(uint32_t arg)
{
    alias_u32 *const env_slot = (alias_u32 *)(void *)lld_test_env;
    uint8_t *const env = (uint8_t *)(uintptr_t)*env_slot;

    if (env == 0)
        return arg;

    if (env[38] == 1) {
        void **const funcs = r_ip_funcs_p;
        uint32_t handle = *(const alias_u16 *)(const void *)(env + 36);
        test_callback_t callback =
            (test_callback_t)funcs[arg != 0 ? 52 : 51];
        callback(handle);
    }

    void **const funcs = r_modules_funcs_p;
    void *const current_env = (void *)(uintptr_t)*env_slot;
    uint32_t result = ((cleanup_callback_t)funcs[68])(current_env);
    *env_slot = 0;
    return result;
}
