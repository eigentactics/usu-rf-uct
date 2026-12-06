/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_lld_sync_start(void *, uint32_t);
extern void **r_plf_funcs_p;
extern uint8_t lld_sync_env[];

typedef const uint8_t *(*config_fn)(uint32_t);
typedef uintptr_t (*register_base_fn)(uint32_t);
typedef uint32_t sync_env_word __attribute__((__may_alias__));

static inline void *platform_slot(unsigned int index)
{
    return ((void *volatile *)r_plf_funcs_p)[index];
}

uint32_t r_lld_sync_start_eco(void *arg, uint32_t a1)
{
    uintptr_t index = (uintptr_t)arg;
    uint32_t result = r_lld_sync_start(arg, a1);

    /* The call through slot 14 receives the start result in a0. */
    const volatile uint8_t *config = ((config_fn)platform_slot(14))(result);
    if (index >= config[13])
        return result;

    const volatile sync_env_word *env =
        (const volatile sync_env_word *)(const void *)lld_sync_env;
    if (env[index] == 0)
        return result;

    uintptr_t read_base = ((register_base_fn)platform_slot(47))(1024);
    uintptr_t offset = index * 90u;
    register_base_fn write_base_fn = (register_base_fn)platform_slot(47);
    uint16_t value = *(const volatile uint16_t *)(read_base + offset);
    uintptr_t write_base = write_base_fn(1024);
    *(volatile uint16_t *)(write_base + offset) =
        (uint16_t)(value & 0xffdfu);

    return result;
}
