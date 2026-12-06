/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_multicast_forwarding_enabled[];

uint32_t esp_openthread_multicast_forwarding_set_enabled(uint32_t enabled)
{
    __asm__ __volatile__("fence rw,w" ::: "memory");
    *(volatile uint8_t *)s_multicast_forwarding_enabled = (uint8_t)enabled;
    __asm__ __volatile__("fence rw,rw" ::: "memory");
    return enabled;
}
