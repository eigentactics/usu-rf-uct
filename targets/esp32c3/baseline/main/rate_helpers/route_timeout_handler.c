/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_openthread_route_table_remove_route_entry(
    uint32_t, uint32_t, uint32_t);
extern uint32_t sys_timeout(uint32_t, uint32_t (*)(uint32_t), uint32_t);

uint32_t route_timeout_handler(uint32_t entry)
{
    register uint32_t arg __asm__("a0") = entry;
    uint32_t incoming_a1;

    /* The removal tail call forwards the incoming a1 unchanged. */
    __asm__ volatile ("mv %0, a1"
                      : "=&r"(incoming_a1), "+r"(arg)
                      :
                      : "a1", "memory");
    entry = arg;

    const uint32_t max_chunk = UINT32_C(0x10624d);
    uint32_t *remaining = (uint32_t *)((uintptr_t)entry + 48u);
    uint32_t seconds = *remaining;

    if (seconds <= max_chunk)
        return esp_openthread_route_table_remove_route_entry(
            entry, incoming_a1, entry);

    seconds -= max_chunk;
    *remaining = seconds;

    uint32_t delay_ms = seconds <= max_chunk
        ? seconds * UINT32_C(1000)
        : UINT32_C(0x3ffffcc8);
    return sys_timeout(delay_ms, route_timeout_handler, entry);
}
