/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern void **r_modules_funcs_p;
extern int ets_printf(const char *, ...);

typedef int32_t log_level_word_t __attribute__((__may_alias__));
typedef uint32_t (*module_fn_t)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_update_rxbuf_isr(void)
{
    volatile uint32_t *const rxbuf =
        (volatile uint32_t *)(uintptr_t)0x600312d0u;
    volatile uint32_t *const rxbuf_log =
        (volatile uint32_t *)(uintptr_t)0x60031024u;

    if (*(const volatile log_level_word_t *)g_bt_plf_log_level > 3) {
        uint32_t first = *rxbuf;
        uint32_t second = *rxbuf_log;
        ets_printf("RXBUF Update ISR  %04x %04x\n", (int)(first & 0x7fffu), (int)(second & 0x7fffu));
    }

    uint32_t value = *rxbuf;
    *rxbuf = value & 0xffff7fffu;

    module_fn_t update = (module_fn_t)r_modules_funcs_p[57];
    return update(533u, 1u, 255u);
}
