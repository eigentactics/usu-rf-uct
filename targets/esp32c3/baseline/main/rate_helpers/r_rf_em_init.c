/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

/* Use the external memcpy symbol without compiler builtin expansion. */
extern void *rf_em_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef int32_t log_level_word __attribute__((__may_alias__));
typedef void *(*em_address_fn)(uint32_t);

uint32_t r_rf_em_init(void)
{
    _Alignas(8) uint8_t frequency_table[40];

    for (unsigned int i = 0; i < sizeof frequency_table; ++i)
        frequency_table[i] = (uint8_t)(2u * i);

    if (*(const log_level_word *)g_bt_plf_log_level > 2)
        ets_printf("write freq table, offset %04x\n", 0x100u);

    em_address_fn em_address = (em_address_fn)r_plf_funcs_p[47];
    void *destination = em_address(0x100u);

    return (uint32_t)(uintptr_t)rf_em_memcpy(
        destination, frequency_table, sizeof frequency_table);
}
