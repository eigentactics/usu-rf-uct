/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t _ZN3idf11IcmpSession5MatchERK8ip4_addrt(
    uint32_t session, uint32_t address, uint32_t id)
{
    uintptr_t base = (uintptr_t)session;
    uint32_t input_address = *(const uint32_t *)(uintptr_t)address;
    uint32_t session_address = *(const uint32_t *)(base + 28u);

    if (input_address != session_address)
        return 0u;

    return (uint32_t)*(const uint16_t *)(base + 32u) == id;
}
