/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void **volatile lld_scan_env;

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_lld_read_clock(void);
extern void r_sch_arb_remove(void *element, bool stopped);
extern uint8_t r_sch_arb_insert(void *element);

uint8_t r_lld_scan_restart(void)
{
    if (lld_scan_env == 0)
        return 12;

    for (uint32_t i = 0; i < 2; ++i) {
        volatile unsigned char *scan = lld_scan_env[i];
        if (scan == 0)
            continue;

        uint32_t state = scan[60];
        uint32_t flags = scan[62];
        r_ble_log_internal_x1(UINT32_C(0x40010150),
                              i | (state << 8) | (flags << 16));

        if (scan[60] != 0)
            continue;

        uint32_t now = r_lld_read_clock();
        if (scan[62] == 1)
            continue;

        volatile uint32_t *time = (volatile uint32_t *)(scan + 4);
        uint32_t delta = (*time - now) & UINT32_C(0x0fffffff);
        if (delta <= UINT32_C(60) || delta > UINT32_C(0x08000000))
            continue;

        r_sch_arb_remove((void *)scan, false);
        *time = now;
        (void)r_sch_arb_insert((void *)scan);
    }

    return 0;
}
