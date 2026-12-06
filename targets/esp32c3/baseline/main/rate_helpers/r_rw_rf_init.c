/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);
extern uint32_t bt_rf_coex_hook_register(uintptr_t);

typedef uint32_t rf_word_t __attribute__((__may_alias__));
typedef uintptr_t (*rf_call_t)(uintptr_t);

static inline uint32_t rf_load_word(const void *base, unsigned offset)
{
    return *(const volatile rf_word_t *)((const uint8_t *)base + offset);
}

static inline void rf_store_word(void *base, unsigned offset, uint32_t value)
{
    *(volatile rf_word_t *)((uint8_t *)base + offset) = value;
}

uint32_t r_rw_rf_init(void *out)
{
    rf_call_t call = (rf_call_t)(uintptr_t)
        rf_load_word(r_modules_funcs_p, 960);
    uintptr_t a0 = call((uintptr_t)out);

    void **table = r_modules_funcs_p;
    const volatile uint8_t *rf = (const volatile uint8_t *)a0;
    volatile uint8_t *dst = (volatile uint8_t *)out;

    rf_store_word(out, 36, rf_load_word(table, 528));
    rf_store_word(out, 40, rf_load_word(table, 532));
    rf_store_word(out, 20, rf_load_word(table, 552));
    dst[48] = rf[0];
    dst[49] = rf[1];
    rf_store_word(out, 44, rf_load_word(table, 544));
    rf_store_word(out, 0, rf_load_word(table, 536));
    rf_store_word(out, 32, rf_load_word(table, 540));

    uint32_t word24 = rf_load_word(table, 548);
    uint32_t word28 = rf_load_word(table, 520);
    rf_store_word(out, 24, word24);
    rf_store_word(out, 28, word28);

    uint32_t word4 = rf_load_word(table, 488);
    call = (rf_call_t)(uintptr_t)rf_load_word(table, 484);
    rf_store_word(out, 4, word4);
    a0 = call(a0);

    if ((int32_t)rf_load_word(g_bt_plf_log_level, 0) > 2) {
        a0 = (uintptr_t)ets_printf("%s initialise RF LC Todd\n",
                                   "r_rw_rf_init");
    }

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031078u;
    uint32_t value = *reg;
    *reg = (value & UINT32_C(0xffff0000)) | UINT32_C(0x00000100);

    call = (rf_call_t)(uintptr_t)rf_load_word(r_modules_funcs_p, 440);
    a0 = call(a0);
    return bt_rf_coex_hook_register(a0);
}
