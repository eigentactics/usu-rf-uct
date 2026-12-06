/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *session_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t _ZN3idf10TcpSessionC2EP7raw_pcbRK8ip6_addrtS5_tt(
    uint32_t self, uint32_t pcb, uint32_t src_ip6, uint32_t src_port,
    uint32_t dst_ip6, uint32_t dst_port, uint32_t translated_port)
{
    unsigned char *obj = (unsigned char *)(uintptr_t)self;
    uint32_t dst_ip4;

    *(volatile alias_u32 *)(obj + 0) = pcb;
    session_memcpy(obj + 4, (const void *)(uintptr_t)src_ip6, 20);
    *(volatile alias_u16 *)(obj + 24) = (uint16_t)src_port;

    dst_ip4 = _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(dst_ip6);
    *(volatile alias_u32 *)(obj + 28) = dst_ip4;
    *(volatile alias_u16 *)(obj + 32) = (uint16_t)translated_port;
    *(volatile alias_u16 *)(obj + 34) = (uint16_t)dst_port;
    *(volatile alias_u32 *)(obj + 36) = 0;
    *(volatile alias_u32 *)(obj + 40) = 0;
    *(volatile alias_u32 *)(obj + 44) = 0;

    return dst_ip4;
}
