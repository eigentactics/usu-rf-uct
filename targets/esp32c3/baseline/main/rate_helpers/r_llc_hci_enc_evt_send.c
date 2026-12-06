/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*enc_evt_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*enc_evt_send_fn)(void *);

uint32_t r_llc_hci_enc_evt_send(void *handle, uint32_t status,
                               uint32_t refresh)
{
    enc_evt_alloc_fn alloc = (enc_evt_alloc_fn)r_modules_funcs_p[200 / 4];
    volatile uint8_t *event;

    if (refresh == 0)
        event = alloc(0x1103u, handle, 8u, 6u);
    else
        event = alloc(0x1103u, handle, 48u, 4u);

    *(volatile uint16_t *)(event + 2) = (uint16_t)(uintptr_t)handle;
    if (refresh == 0)
        event[4] = (uint8_t)(status == 0);
    event[0] = (uint8_t)status;

    enc_evt_send_fn send = (enc_evt_send_fn)r_ip_funcs_p[140 / 4];
    return send((void *)event);
}
