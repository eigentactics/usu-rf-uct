/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*eif_init_fn)(uint32_t, void *);
typedef void (*event_register_fn)(uint32_t, void *);
typedef uint32_t (*start_fn)(uint8_t *);

static inline void *const volatile *h4tl_modules(void)
{
    return *(void **volatile *)&r_modules_funcs_p;
}

static inline void h4tl_register_event(uint32_t event, uint32_t slot)
{
    void *const volatile *table = h4tl_modules();
    event_register_fn register_event = (event_register_fn)table[64];
    void *handler = table[slot];

    register_event(event, handler);
}

uint32_t r_h4tl_init(uint32_t index, void *eif)
{
    uint8_t *env = h4tl_env + index * 40u;
    volatile uint8_t *bytes = env;

    bytes[36] = UINT8_MAX;
    bytes[34] = UINT8_MAX;

    uintptr_t entry = *(const volatile alias_u32 *)((const uint8_t *)eif + 8);
    *(volatile alias_u32 *)(env + 0) = (uint32_t)(uintptr_t)eif;
    bytes[22] = (uint8_t)index;
    *(volatile alias_u32 *)(env + 24) = 0;

    ((eif_init_fn)entry)(index, eif);

    h4tl_register_event(8, 38);
    h4tl_register_event(9, 22);
    h4tl_register_event(10, 23);
    h4tl_register_event(11, 21);

    return ((start_fn)h4tl_modules()[30])(env);
}
