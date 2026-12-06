/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*alloc_complete_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint8_t (*read_local_rpa_fn)(const uint8_t *, uint8_t, uint8_t *);
typedef void (*send_complete_fn)(uint8_t *);

uint32_t hci_le_rd_loc_rslv_addr_cmd_handler(uint32_t param, uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    alloc_complete_fn alloc_complete = (alloc_complete_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc_complete(0x1101u, 0u, opcode, 7u);

    event[0] = 0x12u;
    uint8_t addr_type = cmd[0];

    if (addr_type <= 1u) {
        read_local_rpa_fn read_local_rpa = (read_local_rpa_fn)r_ip_funcs_p[160];
        event[0] = read_local_rpa(cmd + 1, addr_type, event + 1);
    }

    send_complete_fn send_complete = (send_complete_fn)r_ip_funcs_p[35];
    send_complete(event);
    return 0u;
}
