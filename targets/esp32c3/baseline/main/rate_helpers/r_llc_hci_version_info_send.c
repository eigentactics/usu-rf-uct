/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*message_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*message_send_fn)(void *);
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_llc_hci_version_info_send(void *handle, uint32_t status, void *info)
{
    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    volatile uint8_t *event = alloc(0x1103u, handle, 12u, 10u);

    *(volatile alias_u16 *)(event + 2) = (uint16_t)(uintptr_t)handle;
    event[0] = (uint8_t)status;

    if (status == 0u) {
        const volatile uint8_t *version = info;

        *(volatile alias_u16 *)(event + 6) =
            *(const volatile alias_u16 *)(version + 2);
        *(volatile alias_u16 *)(event + 8) =
            *(const volatile alias_u16 *)(version + 4);
        event[4] = version[0];
    }

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    return send((void *)event);
}
