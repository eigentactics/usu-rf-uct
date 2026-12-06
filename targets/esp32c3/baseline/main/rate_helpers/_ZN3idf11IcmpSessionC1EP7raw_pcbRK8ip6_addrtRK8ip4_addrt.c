/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *icmp_session_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t _ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt(
    uint32_t self, uint32_t pcb, uint32_t ip6, uint32_t id,
    uint32_t ip4, uint32_t mapped_id)
{
    unsigned char *obj = (unsigned char *)(uintptr_t)self;

    *(volatile alias_u32 *)(obj + 0) = pcb;
    void *result = icmp_session_memcpy(obj + 4, (const void *)(uintptr_t)ip6, 20);

    uint32_t ip4_word = *(const volatile alias_u32 *)(uintptr_t)ip4;
    *(volatile alias_u16 *)(obj + 24) = (uint16_t)id;
    *(volatile alias_u32 *)(obj + 28) = ip4_word;
    *(volatile alias_u16 *)(obj + 32) = (uint16_t)mapped_id;
    *(volatile alias_u32 *)(obj + 36) = 0;
    *(volatile alias_u32 *)(obj + 40) = 0;

    return (uint32_t)(uintptr_t)result;
}
