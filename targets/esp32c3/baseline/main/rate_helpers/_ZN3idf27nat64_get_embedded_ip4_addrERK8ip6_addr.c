/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(uint32_t address)
{
    return *(const uint32_t *)((uintptr_t)address + 12u);
}
