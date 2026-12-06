/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t lld_peer_rpa_res(uint32_t address, uint32_t index);

/* Keep the external memcpy call even when compiler builtins are enabled. */
extern void *copy_peer_address(void *, const void *, size_t) __asm__("memcpy");

static uintptr_t exchange_memory_address(uint16_t offset)
{
    typedef uintptr_t (*translate_fn)(uint16_t);
    return ((translate_fn)r_plf_funcs_p[47])(offset);
}

uint32_t lld_peer_rpa_to_id(uint32_t address, uint32_t address_type)
{
    uint8_t *peer = (uint8_t *)(uintptr_t)address;
    volatile uint8_t *type = (volatile uint8_t *)(uintptr_t)address_type;

    if (type == NULL || peer == NULL || *type != 1 ||
        (peer[5] & 0xc0u) != 0x40u)
        return 0;

    for (uint32_t index = 0; index < 10; ++index) {
        uint32_t offset = 52u * index;
        uintptr_t entry = exchange_memory_address(0x0c60u) + offset;

        if ((*(const volatile uint16_t *)entry & 0x8000u) == 0)
            continue;

        uint32_t result = lld_peer_rpa_res(address, index);
        if (result == 0)
            continue;

        entry = exchange_memory_address(0x0c60u) + offset;
        *type = (uint8_t)(*(const volatile uint16_t *)entry & 1u);

        uintptr_t identity = exchange_memory_address((uint16_t)(0x0c78u + offset));
        copy_peer_address(peer, (const void *)identity, 6);
        return result;
    }

    return 0;
}
