/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint8_t (*update_list_fn)(uint8_t, uint32_t, const uint8_t *);
typedef void *(*allocate_message_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*send_message_fn)(void *);

uint32_t f_hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg2;

    const uint8_t *cmd = (const uint8_t *)(uintptr_t)arg1;
    const uint32_t *type_field = (const uint32_t *)(cmd + 4);
    const uint8_t *data = cmd + 8;

    update_list_fn update = (update_list_fn)r_ip_funcs_p[0x8cc / 4];
    uint8_t status = update(cmd[0], *type_field, data);

    allocate_message_fn allocate =
        (allocate_message_fn)r_modules_funcs_p[0xc8 / 4];
    uint8_t *reply = allocate(0x1101, (uint16_t)arg3, 0xfd08, 12);

    reply[0] = status;
    uint8_t operation = cmd[0];
    reply[1] = operation;

    uint32_t type = *type_field;
    size_t length = type == 0 ? 6 : type == 1 ? 4 : 0;
    if (operation == 2)
        length = 0;

    reply[2] = (uint8_t)length;
    reply[3] = 0;
    reply[4] = 0;
    reply[5] = 0;
    memcpy(reply + 6, data, length);

    send_message_fn send = (send_message_fn)r_ip_funcs_p[0x8c / 4];
    send(reply);
    return 0;
}
