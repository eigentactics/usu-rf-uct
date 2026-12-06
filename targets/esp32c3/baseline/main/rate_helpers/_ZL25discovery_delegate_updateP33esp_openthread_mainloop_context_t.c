/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL15s_mdns_event_fd[];

typedef int32_t alias_i32 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t(uint32_t arg)
{
    int32_t fd = *(const alias_i32 *)(const void *)_ZL15s_mdns_event_fd;
    if (fd < 0)
        return arg;

    unsigned char *context = (unsigned char *)(uintptr_t)arg;
    if (fd < 64) {
        uint32_t index = (uint32_t)fd >> 5;
        uint32_t mask = UINT32_C(1) << ((uint32_t)fd & 31u);
        *(alias_u32 *)(void *)(context + 4u * index) |= mask;
        *(alias_u32 *)(void *)(context + 16u + 4u * index) |= mask;
    }

    alias_i32 *max_fd = (alias_i32 *)(void *)(context + 24u);
    if (*max_fd < fd)
        *max_fd = fd;

    return arg;
}
