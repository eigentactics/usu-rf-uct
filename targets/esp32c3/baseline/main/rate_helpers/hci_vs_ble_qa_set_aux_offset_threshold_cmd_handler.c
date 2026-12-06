/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t lld_aux_ptr_thr_set(uint32_t, uint32_t);

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;
    const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *reply = alloc(0x1101, (uint16_t)arg3, 0xfd13, 2);

    uint32_t first = read_le32(params);
    uint32_t second = read_le32(params + 4);
    reply[0] = lld_aux_ptr_thr_set(first, second);
    reply[1] = (uint8_t)arg0;

    ((msg_send_fn)r_ip_funcs_p[35])(reply);
    return 0;
}
