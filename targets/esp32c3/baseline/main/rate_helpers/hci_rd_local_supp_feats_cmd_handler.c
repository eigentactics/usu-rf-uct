/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*alloc_event_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_event_fn)(uint8_t *);

uint32_t hci_rd_local_supp_feats_cmd_handler(uint32_t unused, uint32_t opcode)
{
    (void)unused;

    alloc_event_fn alloc_event = (alloc_event_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc_event(0x1101u, 0u, opcode, 9u);

    memset(event + 1, 0, 8);
    event[5] = 0x60;
    event[0] = 0;

    send_event_fn send_event = (send_event_fn)r_ip_funcs_p[35];
    send_event(event);

    return 0;
}
