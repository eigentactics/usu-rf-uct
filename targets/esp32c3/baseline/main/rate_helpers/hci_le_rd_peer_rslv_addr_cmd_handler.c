/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint8_t (*peer_addr_read_fn)(const uint8_t *, uint8_t, uint8_t *);
typedef void (*msg_send_fn)(void *);

uint32_t hci_le_rd_peer_rslv_addr_cmd_handler(uint32_t param, uint32_t src_id)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *event = alloc(0x1101, 0, src_id, 7);

    event[0] = 0x12;
    uint8_t addr_type = cmd[0];
    if (addr_type <= 1) {
        peer_addr_read_fn read_addr =
            (peer_addr_read_fn)r_ip_funcs_p[644 / 4];
        event[0] = read_addr(cmd + 1, addr_type, event + 1);
    }

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[140 / 4];
    send(event);
    return 0;
}
