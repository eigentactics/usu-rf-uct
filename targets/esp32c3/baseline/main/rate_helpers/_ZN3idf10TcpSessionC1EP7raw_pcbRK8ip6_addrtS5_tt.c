/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *copy_ip6_addr(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(
    const void *);

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

uint32_t _ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt(
    uint32_t self, uint32_t pcb, uint32_t src_addr, uint32_t src_port,
    uint32_t dst_addr, uint32_t dst_port, uint32_t translated_port)
{
    unsigned char *session = (unsigned char *)(uintptr_t)self;

    *(alias_u32 *)(session + 0) = pcb;
    copy_ip6_addr(session + 4, (const void *)(uintptr_t)src_addr, 20);
    *(alias_u16 *)(session + 24) = (uint16_t)src_port;

    uint32_t embedded_ip4 =
        _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(
            (const void *)(uintptr_t)dst_addr);

    *(alias_u32 *)(session + 28) = embedded_ip4;
    *(alias_u16 *)(session + 32) = (uint16_t)translated_port;
    *(alias_u16 *)(session + 34) = (uint16_t)dst_port;
    *(alias_u32 *)(session + 36) = 0;
    *(alias_u32 *)(session + 40) = 0;
    *(alias_u32 *)(session + 44) = 0;

    return embedded_ip4;
}
