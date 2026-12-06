/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t hci_set_evt_mask_page_2_cmd_handler(uint32_t mask, uint32_t opcode)
{
    typedef uint32_t (*set_event_mask_fn)(uint32_t, uint32_t);
    typedef void (*send_cmd_complete_fn)(uint32_t, uint32_t);

    set_event_mask_fn set_event_mask =
        (set_event_mask_fn)r_ip_funcs_p[128 / 4];
    uint32_t status = set_event_mask(mask, 2u);

    send_cmd_complete_fn send_cmd_complete =
        (send_cmd_complete_fn)r_ip_funcs_p[1208 / 4];
    send_cmd_complete(opcode, status);

    return 0u;
}
