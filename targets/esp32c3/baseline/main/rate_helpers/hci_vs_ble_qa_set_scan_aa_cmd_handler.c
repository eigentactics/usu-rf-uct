/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern int esp_ble_scan_aa_setting(uint16_t, uint16_t);

typedef uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_scan_aa_cmd_handler(uint32_t arg0,
                                              uint32_t arg1,
                                              uint32_t arg2,
                                              uint32_t arg3)
{
    const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *reply = alloc(0x1101u, arg3, 0xfd13u, 2u);

    (void)arg2;
    reply[0] = 0;

    uint8_t b3 = params[3];
    uint8_t b1 = params[1];
    uint8_t b2 = params[2];
    uint8_t b0 = params[0];
    uint16_t low = (uint16_t)(b0 | ((uint32_t)b1 << 8));
    uint16_t high = (uint16_t)(b2 | ((uint32_t)b3 << 8));

    if (esp_ble_scan_aa_setting(low, high) != 0)
        reply[0] = 0x12;

    reply[1] = (uint8_t)arg0;
    ((msg_send_fn)r_ip_funcs_p[35])(reply);
    return 0;
}
