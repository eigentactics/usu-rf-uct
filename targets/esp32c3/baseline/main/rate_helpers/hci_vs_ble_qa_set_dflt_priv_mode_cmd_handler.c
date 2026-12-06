/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_dis_privacy_err_report(bool disable);

typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t hci_vs_ble_qa_set_dflt_priv_mode_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101u, arg3, 0xfd13u, 2u);

    const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
    esp_ble_dis_privacy_err_report(params[0] != 0);

    volatile uint8_t *bytes = event;
    bytes[1] = (uint8_t)arg0;
    bytes[0] = 0;

    send_fn send = (send_fn)r_ip_funcs_p[35];
    send(event);
    return 0;
}
