/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t _ZN3idf11IcmpSessionC2EP7raw_pcbRK8ip6_addrtRK8ip4_addrt(
    uint32_t self, uint32_t pcb, uint32_t ip6, uint32_t first_id,
    uint32_t ip4, uint32_t second_id)
{
    uint8_t *obj = (uint8_t *)(uintptr_t)self;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    *(volatile uint32_t *)(obj + 0) = pcb;
    void *result = copy(obj + 4, (const void *)(uintptr_t)ip6, 20);

    uint32_t addr = *(const volatile uint32_t *)(uintptr_t)ip4;
    *(volatile uint16_t *)(obj + 24) = (uint16_t)first_id;
    *(volatile uint32_t *)(obj + 28) = addr;
    *(volatile uint16_t *)(obj + 32) = (uint16_t)second_id;
    *(volatile uint32_t *)(obj + 36) = 0;
    *(volatile uint32_t *)(obj + 40) = 0;

    return (uint32_t)(uintptr_t)result;
}
