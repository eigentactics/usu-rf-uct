/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_sync_start_eco[];
extern uint8_t r_lld_sync_insert_eco[];
extern uint8_t r_lld_scan_frm_eof_isr_eco[];

uint32_t ble_ext_scan_funcs_reset(void)
{
    /* The original leaves a0 unchanged; the ABI supplies no argument in it. */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    uint32_t result = entry_a0;

    void *volatile *table = r_ip_funcs_p;
    table[368 / 4] = r_lld_sync_start_eco;
    table[2224 / 4] = r_lld_sync_start_eco;
    table[1956 / 4] = r_lld_sync_insert_eco;
    table[2228 / 4] = r_lld_sync_insert_eco;
    table[1012 / 4] = r_lld_scan_frm_eof_isr_eco;
    table[2220 / 4] = r_lld_scan_frm_eof_isr_eco;

    return result;
}
