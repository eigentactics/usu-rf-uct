/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void nat64_get_prefix(void *prefix);
extern void *nat64_copy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

uint32_t _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(
    uint32_t result, uint32_t ip4_addr)
{
    _Alignas(8) unsigned char prefix[20];
    unsigned char *dst = (unsigned char *)(uintptr_t)result;

    nat64_get_prefix(prefix);
    nat64_copy(dst, prefix, sizeof prefix);

    uint32_t ip4 = *(const uint32_t *)(uintptr_t)ip4_addr;
    *(uint32_t *)(dst + 12) = ip4;

    return result;
}
