/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*alloc_event_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*send_event_fn)(void *);

uint32_t hci_le_rd_rslv_list_size_cmd_handler(uint32_t unused, uint32_t opcode)
{
    (void)unused;

    alloc_event_fn alloc_event = (alloc_event_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc_event(0x1101, 0, (uint16_t)opcode, 2);

    event[0] = 0;
    event[1] = 10;

    send_event_fn send_event = (send_event_fn)r_ip_funcs_p[35];
    send_event(event);

    return 0;
}
