/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t ble_txpwr_get(uint32_t power_type, uint32_t handle);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_txpwr_lvl_cmd_handler(uint32_t arg0,
                                               uint32_t arg1,
                                               uint32_t arg2,
                                               uint32_t arg3)
{
    uint8_t selector = *(const uint8_t *)(uintptr_t)arg1;
    uint32_t power_type;
    void *message;
    volatile uint8_t *payload;
    uint32_t power;
    void **ip_funcs;
    msg_send_fn send;

    (void)arg2;

    if (selector <= 8) {
        power_type = 4;
    } else {
        switch (selector) {
        case 9:  power_type = 1; break;
        case 10: power_type = 2; break;
        case 11: power_type = 0; break;
        default: power_type = 5; break;
        }
    }

    message = ((msg_alloc_fn)r_modules_funcs_p[50])(0x1101u, arg3,
                                                  0xfd13u, 6u);
    payload = message;
    payload[0] = (power_type == 5) ? 0x12u : 0u;
    payload[1] = (uint8_t)arg0;

    power = ble_txpwr_get(power_type, 0xffffu);
    payload[3] = (uint8_t)(power >> 8);
    payload[4] = (uint8_t)(power >> 16);
    ip_funcs = r_ip_funcs_p;
    payload[2] = (uint8_t)power;
    send = (msg_send_fn)ip_funcs[35];
    payload[5] = (uint8_t)(power >> 24);

    send(message);
    return 0;
}
