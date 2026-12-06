/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*hci_call_a0_t)(uint32_t);

uint32_t r_hci_tl_hci_tx_done_evt_handler(void)
{
    hci_call_a0_t first = (hci_call_a0_t)r_modules_funcs_p[236u / 4u];
    uint32_t a0 = first(5u);

    /* The original tail call leaves a0 as set by the first call. */
    hci_call_a0_t next = (hci_call_a0_t)r_ip_funcs_p[100u / 4u];
    return next(a0);
}
