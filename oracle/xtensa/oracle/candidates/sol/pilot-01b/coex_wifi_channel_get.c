/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);
extern char dram1_6[];
extern const char rodata___func___0[];
extern int coexist_printf(const char *format, ...);
extern void **g_coa_funcs_p;

int coex_wifi_channel_get(uint8_t *primary, uint8_t *secondary)
{
    if (primary == NULL || secondary == NULL) {
        unsigned int (*in_isr)(void);
        memcpy(&in_isr, &g_coa_funcs_p[11], sizeof in_isr);
        unsigned int isr = in_isr();
        coexist_printf(dram1_6, isr, rodata___func___0);
        return 0x102;
    }

    if (coex_schm_lock() != 0)
        return -1;

    *primary = coex_schm_env[24];
    *secondary = coex_schm_env[25];
    coex_schm_unlock();
    return 0;
}
