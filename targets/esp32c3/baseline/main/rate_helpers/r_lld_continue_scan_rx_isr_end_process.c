/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_lld_continue_scan_rx_isr_end_process(uint32_t scan_id)
{
    typedef const volatile uint8_t *(*get_status_fn)(uint32_t);
    typedef void (*assert_fn)(const char *, const char *, uint32_t);
    typedef uint32_t (*end_process_fn)(uint32_t);

    const uint8_t *scan_table;
    volatile uint8_t *scan;
    uint32_t result = scan_id;

    __builtin_memcpy(&scan_table, lld_scan_env, sizeof scan_table);
    __builtin_memcpy(&scan, scan_table + (scan_id << 2), sizeof scan);

    uint8_t state = scan[62];
    uint8_t pending = scan[61];

    if (state == 2 || (scan[67] == 0 && state == 1)) {
        if (pending == 3) {
            get_status_fn get_status = (get_status_fn)r_plf_funcs_p[60];
            const volatile uint8_t *status = get_status(scan_id);

            if (status[24] == 0)
                ((assert_fn)r_plf_funcs_p[2])(0, "lld_scan.c", 1360);

            result = ((end_process_fn)r_ip_funcs_p[274])(scan_id);
        }

        scan[62] = 0;
        scan[61] = 0;
    } else if (pending == 2) {
        scan[61] = 0;
    }

    return result;
}
