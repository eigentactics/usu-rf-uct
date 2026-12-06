/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_disable_adv_delay(bool disable);

typedef void *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_vs_ble_qa_dis_adv_delay_cmd_handler(uint32_t status,
                                                uint32_t command_addr,
                                                uint32_t unused,
                                                uint32_t destination)
{
    (void)unused;

    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    void *message = alloc(0x1101u, destination, 0xfd13u, 2u);

    const uint8_t *command = (const uint8_t *)(uintptr_t)command_addr;
    esp_ble_disable_adv_delay(command[0] != 0);

    volatile uint8_t *response = (volatile uint8_t *)message;
    response[1] = (uint8_t)status;
    response[0] = 0;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(message);

    return 0;
}
