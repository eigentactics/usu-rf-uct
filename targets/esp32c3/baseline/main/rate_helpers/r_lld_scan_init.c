/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_sync_env[];
extern void **r_modules_funcs_p;

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint32_t (*scan_module_fn)(void *);

static inline uint32_t scan_load_word(const void *address)
{
    return *(const volatile scan_word_t *)address;
}

static inline void scan_clear_word(void *address)
{
    *(volatile scan_word_t *)address = 0;
}

static inline uint32_t scan_module_call(uint32_t address)
{
    scan_module_fn fn = (scan_module_fn)r_modules_funcs_p[272u / 4u];
    return fn((void *)(uintptr_t)address);
}

uint32_t r_lld_scan_init(uint32_t mode)
{
    if (mode == 1u) {
        scan_clear_word(lld_scan_env);
        scan_clear_word(lld_scan_sync_env);
        return mode;
    }

    if (mode != 2u)
        return mode;

    uint32_t result = scan_load_word(lld_scan_sync_env);
    if (result != 0u) {
        result = scan_module_call(result);
        scan_clear_word(lld_scan_sync_env);
    }

    uint32_t env = scan_load_word(lld_scan_env);
    if (env == 0u)
        return result;

    uint32_t entry = scan_load_word((const void *)(uintptr_t)env);
    if (entry != 0u)
        (void)scan_module_call(entry);

    env = scan_load_word(lld_scan_env);
    entry = scan_load_word((const void *)(uintptr_t)(env + 4u));
    if (entry != 0u)
        (void)scan_module_call(entry);

    result = scan_module_call(scan_load_word(lld_scan_env));
    scan_clear_word(lld_scan_env);
    return result;
}
