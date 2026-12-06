/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern int ble_txpwr_set(uint32_t, uint32_t, uint32_t);

typedef uint8_t *(*alloc_event_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_event_fn)(uint8_t *);

uint32_t hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    alloc_event_fn alloc_event = (alloc_event_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc_event(0x1101u, arg3, 0xfd13u, 2u);
    event[0] = 0;

    const uint8_t *cmd = (const uint8_t *)(uintptr_t)arg1;
    uint32_t power = (uint32_t)cmd[1]
                   | ((uint32_t)cmd[2] << 8)
                   | ((uint32_t)cmd[3] << 16)
                   | ((uint32_t)cmd[4] << 24);
    uint32_t handle = (uint32_t)cmd[5] | ((uint32_t)cmd[6] << 8);

    if (ble_txpwr_set(cmd[0], handle, power) != 0)
        event[0] = 0x12u;

    event[1] = (uint8_t)arg0;
    ((send_event_fn)r_ip_funcs_p[35])(event);
    return 0;
}
