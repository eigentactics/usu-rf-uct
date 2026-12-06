/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;

uint32_t llm_ext_adv_get_own_addr(uint32_t adv_index,
                                 uint32_t own_addr_type,
                                 uint32_t destination)
{
    const unsigned char *env = p_llm_env;
    const void *source;

    if (env[215] == 1u)
        return destination;

    if ((own_addr_type & 1u) == 0u) {
        source = env + 12;
    } else {
        uint32_t table = (uint32_t)env[8]
                       | ((uint32_t)env[9] << 8)
                       | ((uint32_t)env[10] << 16)
                       | ((uint32_t)env[11] << 24);
        uint32_t address = table + adv_index * 68u + 4u;
        source = (const void *)(uintptr_t)address;
    }

    /* Keep the external call even when the compiler recognizes memcpy. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    return (uint32_t)(uintptr_t)copy((void *)(uintptr_t)destination, source, 6u);
}
