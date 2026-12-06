/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t hci_le_rd_wl_size_cmd_handler(uint32_t unused, uint32_t opcode)
{
    typedef uint8_t *(*alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
    typedef void (*send_fn)(void *);

    (void)unused;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101, 0, (uint16_t)opcode, 2);

    response[0] = 0;
    response[1] = 12;

    send_fn send = (send_fn)r_ip_funcs_p[35];
    send(response);

    return 0;
}
