/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint32_t (*scan_rx_fn)(uint32_t);
typedef uint32_t (*scan_check_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_scan_frm_rx_isr(uint32_t index)
{
    uint32_t env = *(const scan_word_t *)(const void *)lld_scan_env;

    if (env != 0) {
        uintptr_t slot = (uintptr_t)env + (index << 2);
        if (*(const scan_word_t *)slot != 0)
            return ((scan_rx_fn)r_ip_funcs_p[258])(index);
    }

    /* The disassembly gives the .LC0 relocation, but not its contents.
       The empty string is a placeholder for that diagnostic argument. */
    return ((scan_check_fn)r_plf_funcs_p[2])(0, "lld_scan.c", 2578);
}
