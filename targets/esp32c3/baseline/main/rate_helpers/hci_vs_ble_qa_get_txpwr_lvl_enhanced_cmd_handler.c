/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t ble_txpwr_get(uint8_t type, uint16_t handle);

typedef uint8_t *(*cmd_complete_alloc_fn)(uint16_t, uint16_t,
                                         uint16_t, uint16_t);
typedef void (*event_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    cmd_complete_alloc_fn alloc =
        (cmd_complete_alloc_fn)r_modules_funcs_p[50];
    volatile uint8_t *event = alloc(0x1101, (uint16_t)arg3, 0xfd13, 6);

    event[1] = (uint8_t)arg0;
    event[0] = 0;

    const volatile uint8_t *params =
        (const volatile uint8_t *)(uintptr_t)arg1;
    uint16_t handle = (uint16_t)params[2] << 8;
    handle |= params[1];
    uint8_t type = params[0];
    uint32_t power = ble_txpwr_get(type, handle);

    event[3] = (uint8_t)(power >> 8);
    event[4] = (uint8_t)(power >> 16);
    event[2] = (uint8_t)power;
    event_send_fn send = (event_send_fn)r_ip_funcs_p[35];
    event[5] = (uint8_t)(power >> 24);
    send((void *)event);

    return 0;
}
