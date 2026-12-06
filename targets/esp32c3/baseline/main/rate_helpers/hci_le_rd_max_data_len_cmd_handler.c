/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t hci_le_rd_max_data_len_cmd_handler(uint32_t unused, uint32_t opcode)
{
    (void)unused;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    unsigned char *event = alloc(0x1101u, 0u, opcode, 10u);

    *(volatile unsigned char *)(event + 0) = 0;
    send_fn send = (send_fn)r_ip_funcs_p[35];

    *(volatile uint16_t *)(event + 6) = 251u;
    *(volatile uint16_t *)(event + 8) = 0x4290u;
    *(volatile uint16_t *)(event + 2) = 251u;
    *(volatile uint16_t *)(event + 4) = 0x4290u;

    send(event);
    return 0u;
}
