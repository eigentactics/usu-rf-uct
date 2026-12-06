/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_enable_ch_assess(uint8_t, uint8_t);

uint32_t hci_vs_ble_qa_enable_ch_assess_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_fn)(void *);

    (void)arg2;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101u, arg3, 0xfd13u, 2u);

    const volatile uint8_t *params =
        (const volatile uint8_t *)(uintptr_t)arg1;
    uint8_t second = params[1];
    uint8_t first = params[0];
    esp_ble_enable_ch_assess(first, second);

    volatile uint8_t *out = event;
    out[1] = (uint8_t)arg0;
    out[0] = 0;

    send_fn send = (send_fn)r_ip_funcs_p[35];
    send(event);

    return 0;
}
