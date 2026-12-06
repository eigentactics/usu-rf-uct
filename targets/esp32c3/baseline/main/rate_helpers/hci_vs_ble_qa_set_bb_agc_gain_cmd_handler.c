/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void bt_bb_set_max_gain(uint32_t enabled, uint32_t gain);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_bb_agc_gain_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    volatile uint8_t *reply = alloc(0x1101u, arg3, 0xfd13u, 2u);
    const volatile uint8_t *params = (const volatile uint8_t *)(uintptr_t)arg1;

    uint32_t enabled = params[0];
    uint32_t gain = params[1];
    bt_bb_set_max_gain(enabled != 0u, gain);

    reply[1] = (uint8_t)arg0;
    reply[0] = 0u;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[140 / 4];
    send((void *)reply);
    return 0u;
}
