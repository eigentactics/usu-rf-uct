/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void bt_bb_set_rx_sense(uint8_t enabled, uint8_t mode,
                               uint8_t threshold);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_rx_sense_thresh_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    void *response = alloc(0x1101u, arg3, 0xfd13u, 2u);

    const volatile uint8_t *params =
        (const volatile uint8_t *)(uintptr_t)arg1;
    uint8_t sign = params[2];
    uint8_t raw = params[2];
    uint8_t enabled = params[0] != 0;
    uint8_t mode = params[1];
    uint8_t threshold = (sign & 0x80u) ? raw : (uint8_t)(0u - raw);

    bt_bb_set_rx_sense(enabled, mode, threshold);

    volatile uint8_t *reply = (volatile uint8_t *)response;
    reply[1] = (uint8_t)arg0;
    reply[0] = 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[140 / 4];
    send(response);
    return 0;
}
