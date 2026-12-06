/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);
extern char dram1_6[];
extern const char rodata___func___0[];
extern int coexist_printf(const char *format, ...);
extern void **g_coa_funcs_p;

int coex_wifi_channel_get(uint8_t *primary, uint8_t *secondary)
{
    if (primary == 0 || secondary == 0) {
        /* The adapter slot holds a function address on Xtensa. */
        union {
            void *slot;
            int (*query)(void);
        } in_isr = { .slot = g_coa_funcs_p[44 / 4] };

        int is_in_isr = in_isr.query();
        coexist_printf(dram1_6, is_in_isr, rodata___func___0);
        return 0x102;
    }

    if (coex_schm_lock() != 0) {
        return -1;
    }

    /* Keep the byte accesses in order when an output aliases the environment. */
    const volatile uint8_t *env = coex_schm_env;
    *(volatile uint8_t *)primary = env[24];
    *(volatile uint8_t *)secondary = env[25];

    coex_schm_unlock();
    return 0;
}
