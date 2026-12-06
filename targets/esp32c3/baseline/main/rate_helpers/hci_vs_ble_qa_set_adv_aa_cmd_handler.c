/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t esp_ble_adv_aa_setting(uint16_t, uint16_t);

typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t hci_vs_ble_qa_set_adv_aa_cmd_handler(uint32_t arg0, uint32_t arg1,
                                            uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101u, arg3, 0xfd13u, 2u);
    event[0] = 0;

    const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
    uint32_t b3 = params[3];
    uint32_t b1 = params[1];
    uint32_t b2 = params[2];
    uint32_t b0 = params[0];

    if (esp_ble_adv_aa_setting((uint16_t)(b0 | (b1 << 8)),
                               (uint16_t)(b2 | (b3 << 8))) != 0u) {
        event[0] = 0x12u;
    }

    event[1] = (uint8_t)arg0;
    send_fn send = (send_fn)r_ip_funcs_p[35];
    send(event);
    return 0u;
}
