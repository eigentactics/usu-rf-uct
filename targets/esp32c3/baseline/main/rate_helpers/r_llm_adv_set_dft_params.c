/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*coex_fn)(uint32_t, uint32_t, void *);

static inline uintptr_t load_env(void)
{
    return (uintptr_t)*(void *volatile *)&p_llm_env;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile unsigned char *)addr = value;
}

uint32_t r_llm_adv_set_dft_params(uint32_t id)
{
    const uint32_t offset = id * 68u;
    uintptr_t slot = load32(load_env() + 8u) + offset;

    if (load32(slot) != 0u)
        ((assert_fn)r_plf_funcs_p[2])(0u, "llm_adv.c", 3295u);

    slot = load32(load_env() + 8u) + offset;
    uint32_t allocated = ((alloc_fn)r_modules_funcs_p[50])(0u, 0u, 0u, 26u);
    const uintptr_t env = load_env();
    store32(slot, allocated);

    const uintptr_t params = load32(load32(env + 8u) + offset);
    store8(params, 0xffu);
    store16(params + 2u, 19u);
    store16(params + 8u, 8u);
    store16(params + 4u, 2048u);
    store16(params + 6u, 0u);
    store16(params + 10u, 7u);
    store8(params + 12u, 0u);

    /* Keep the external call and its return value even with builtins enabled. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    uint32_t result = (uint32_t)(uintptr_t)clear((void *)(params + 13u), 0, 6u);

    store16(params + 20u, 383u);
    store8(params + 19u, 0u);
    store16(params + 22u, 256u);
    store16(params + 24u, 0u);

    slot = load32(env + 8u) + offset;
    store32(slot + 4u, load32(env + 12u));
    store16(slot + 8u, load16(env + 16u));
    store8(slot + 64u, 1u);

    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_fn hook = (coex_fn)hooks[1];
        if (hook != NULL) {
            uint32_t hook_params[3] = {2048u, 7u, 0u};
            result = hook(id, 0u, hook_params);
        }
    }

    return result;
}
