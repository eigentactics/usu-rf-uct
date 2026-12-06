/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern void **r_modules_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) env_word_t;

static inline uint32_t init_env_load(void)
{
    return *(volatile env_word_t *)(void *)lld_init_env;
}

static inline void init_env_clear(void)
{
    *(volatile env_word_t *)(void *)lld_init_env = 0;
}

static inline uint32_t init_field_load(uint32_t env, uint32_t offset)
{
    return *(const volatile env_word_t *)(uintptr_t)(env + offset);
}

static inline uint32_t init_module_call(unsigned int slot, uint32_t arg)
{
    void **table = *(void **volatile *)&r_modules_funcs_p;
    void *entry = ((void *volatile *)table)[slot];
    register uint32_t a0 __asm__("a0") = arg;

    /* Capture the raw RV32 a0 value, even if the hook is declared void. */
    __asm__ volatile (
        "jalr ra, 0(%[entry])"
        : "+r"(a0)
        : [entry] "r"(entry)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return a0;
}

uint32_t r_lld_init_init(uint32_t mode)
{
    uint32_t env;
    uint32_t value;
    uint32_t result;

    if (mode == 1) {
        init_env_clear();
        return mode;
    }

    if (mode != 2)
        return mode;

    env = init_env_load();
    if (env == 0)
        return mode;

    value = init_field_load(env, 8);
    if (value != 0)
        (void)init_module_call(216 / 4, value - 12u);

    value = init_field_load(init_env_load(), 0);
    if (value != 0)
        (void)init_module_call(272 / 4, value);

    value = init_field_load(init_env_load(), 4);
    if (value != 0)
        (void)init_module_call(272 / 4, value);

    result = init_module_call(272 / 4, init_env_load());
    init_env_clear();
    return result;
}
