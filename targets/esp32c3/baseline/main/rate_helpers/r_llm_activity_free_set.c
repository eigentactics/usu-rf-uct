/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

typedef uintptr_t alias_uintptr_t __attribute__((__may_alias__));
typedef uint32_t (*activity_callback_t)(void *);

uint32_t r_llm_activity_free_set(uint32_t activity_id)
{
    uintptr_t register_addr = UINT32_C(0x6003132c) + activity_id * 4u;
    *(volatile uint32_t *)register_addr = 0;

    uintptr_t activities =
        *(const alias_uintptr_t *)((uintptr_t)p_llm_env + 8u);
    uintptr_t activity = activities + activity_id * 68u;
    void **ip_funcs = r_ip_funcs_p;

    *(uint8_t *)(activity + 64u) = 0;

    activity_callback_t callback = (activity_callback_t)ip_funcs[445];
    return callback((void *)(activity + 12u));
}
