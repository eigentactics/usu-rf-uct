/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t lld_adv_aux_offset_set(uint32_t offset);

typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_adv_aux_offset_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    message_alloc_fn allocate = (message_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = allocate(0x1101u, arg3, 0xfd13u, 2u);
    const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;

    uint32_t offset = (uint32_t)params[0]
                    | ((uint32_t)params[1] << 8)
                    | ((uint32_t)params[2] << 16)
                    | ((uint32_t)params[3] << 24);

    response[0] = lld_adv_aux_offset_set(offset);
    response[1] = (uint8_t)arg0;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
