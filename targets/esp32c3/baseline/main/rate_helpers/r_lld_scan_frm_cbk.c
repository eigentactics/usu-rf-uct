/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*scan_end_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*scan_event_fn)(uint32_t);
typedef uint32_t (*scan_diag_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_scan_frm_cbk(uint32_t frame, uint32_t scan_id, uint32_t event)
{
    if (scan_id > 1u)
        (void)((scan_diag_fn)r_plf_funcs_p[3])(scan_id, event, "lld_scan.c", 2670u);

    switch (event) {
    case 0u:
    case 1u:
        return ((scan_end_fn)r_ip_funcs_p[253])((uint8_t)scan_id, frame, event);
    case 2u:
        return ((scan_event_fn)r_ip_funcs_p[254])((uint8_t)scan_id);
    case 4u:
        return ((scan_event_fn)r_ip_funcs_p[255])((uint8_t)scan_id);
    default:
        return ((scan_diag_fn)r_plf_funcs_p[3])(scan_id, event, "lld_scan.c", 2692u);
    }
}
