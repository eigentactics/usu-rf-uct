/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_qa_test_enable(uint8_t enable);

typedef void *(*qa_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*qa_send_fn)(void *);

uint32_t hci_vs_ble_qa_test_en_cmd_handler(uint32_t arg0, uint32_t arg1,
                                          uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    qa_alloc_fn alloc = (qa_alloc_fn)r_modules_funcs_p[200 / 4];
    void *reply = alloc(0x1101u, arg3, 0xfd13u, 2u);

    esp_ble_qa_test_enable(*(const uint8_t *)(uintptr_t)arg1);

    volatile uint8_t *bytes = (volatile uint8_t *)reply;
    bytes[1] = (uint8_t)arg0;
    bytes[0] = 0;

    qa_send_fn send = (qa_send_fn)r_ip_funcs_p[140 / 4];
    send(reply);

    return 0;
}
