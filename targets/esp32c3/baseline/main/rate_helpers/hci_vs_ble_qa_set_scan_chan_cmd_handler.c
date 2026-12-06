/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern int esp_ble_scan_channel_setting(uint8_t channel);

typedef void *(*message_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_scan_chan_cmd_handler(uint32_t arg0,
                                                uint32_t arg1,
                                                uint32_t arg2,
                                                uint32_t arg3)
{
    (void)arg2;

    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    unsigned char *response = alloc(0x1101, (uint16_t)arg3, 0xfd13, 2);

    response[0] = 0;
    uint8_t channel = *(const unsigned char *)(uintptr_t)arg1;
    if (esp_ble_scan_channel_setting(channel) != 0)
        response[0] = 0x12;

    response[1] = (uint8_t)arg0;
    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(response);

    return 0;
}
