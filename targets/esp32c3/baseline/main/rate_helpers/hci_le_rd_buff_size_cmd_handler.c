/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_le_rd_buff_size_cmd_handler(void)
{
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    void *msg = alloc(0x1101, 0, 0x2002, 6);
    volatile uint8_t *bytes = msg;

    bytes[0] = 0;
    void **ip_funcs = r_ip_funcs_p;
    bytes[4] = 12;
    msg_send_fn send = (msg_send_fn)ip_funcs[35];
    *(volatile uint16_t *)((uint8_t *)msg + 2) = 251;
    send(msg);

    return 0;
}
