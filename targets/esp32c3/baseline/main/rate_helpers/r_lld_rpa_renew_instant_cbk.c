/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_rpa_renew_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint16_t entry_word_t __attribute__((__may_alias__));

typedef uintptr_t (*map_fn_t)(uint32_t);
typedef uint32_t (*assert_fn_t)(uint32_t, const char *, uint32_t);
typedef void (*renew_fn_t)(void *, uint32_t);
typedef uint32_t (*release_fn_t)(void *);

static inline void **load_table(void **volatile *table)
{
    return *table;
}

static inline void *load_slot(void **table, unsigned slot)
{
    return ((void *volatile *)table)[slot];
}

static inline map_fn_t load_mapper(void **table)
{
    return (map_fn_t)load_slot(table, 188u / 4u);
}

uint32_t r_lld_rpa_renew_instant_cbk(void)
{
    volatile env_word_t *const env =
        (volatile env_word_t *)(void *)lld_rpa_renew_env;
    uint32_t saved_env = *env;
    void **plf = load_table(&r_plf_funcs_p);

    if (saved_env == 0) {
        assert_fn_t report = (assert_fn_t)load_slot(plf, 8u / 4u);
        return report(0, "lld.c", 1137);
    }

    for (uint32_t offset = 0; offset != 520u; offset += 52u) {
        map_fn_t map = load_mapper(load_table(&r_plf_funcs_p));
        volatile entry_word_t *entry =
            (volatile entry_word_t *)(map(0xc60u) + offset);
        if ((*entry & 0x8000u) == 0)
            continue;

        map = load_mapper(load_table(&r_plf_funcs_p));
        entry = (volatile entry_word_t *)(map(0xc60u) + offset);
        plf = load_table(&r_plf_funcs_p);
        uint16_t source_bit5 = *entry;

        map = load_mapper(plf);
        entry = (volatile entry_word_t *)(map(0xc60u) + offset);
        plf = load_table(&r_plf_funcs_p);
        uint16_t source_bit1 = *entry;

        map = load_mapper(plf);
        entry = (volatile entry_word_t *)(map(0xc60u) + offset);
        uint16_t value = *entry;
        value = (uint16_t)((value & ~0x0040u) |
                           (((uint32_t)source_bit5 << 1) & 0x0040u));

        map = load_mapper(load_table(&r_plf_funcs_p));
        entry = (volatile entry_word_t *)(map(0xc60u) + offset);
        map = load_mapper(load_table(&r_plf_funcs_p));
        *entry = value;

        entry = (volatile entry_word_t *)(map(0xc60u) + offset);
        value = *entry;
        value = (uint16_t)((value & ~0x0004u) |
                           (((uint32_t)source_bit1 << 1) & 0x0004u));

        map = load_mapper(load_table(&r_plf_funcs_p));
        entry = (volatile entry_word_t *)(map(0xc60u) + offset);
        *entry = value;
    }

    renew_fn_t renew =
        (renew_fn_t)load_slot(load_table(&r_ip_funcs_p), 1720u / 4u);
    renew((void *)(uintptr_t)saved_env, 1);

    void **modules = load_table(&r_modules_funcs_p);
    uint32_t current_env = *env;
    release_fn_t release = (release_fn_t)load_slot(modules, 272u / 4u);
    uint32_t result = release((void *)(uintptr_t)current_env);
    *env = 0;
    return result;
}
