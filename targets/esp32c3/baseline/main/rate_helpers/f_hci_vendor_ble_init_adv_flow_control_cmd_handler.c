/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*adv_flow_init_fn)(uint32_t, uint32_t, uint32_t);
typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);

static uint32_t read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

uint32_t f_hci_vendor_ble_init_adv_flow_control_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg2;

    uint8_t status = 0x12;
    if (arg1 != 0) {
        const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
        adv_flow_init_fn init = (adv_flow_init_fn)r_ip_funcs_p[1320 / 4];
        init(params[0], read_le16(params + 2), read_le16(params + 4));
        status = 0;
    }

    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *reply = alloc(0x1101, arg3, 0xfd09, 1);
    reply[0] = status;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[140 / 4];
    send(reply);
    return 0;
}
