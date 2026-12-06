/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern uint32_t g_SC_Select;

extern uint32_t sc_pack_handle(void *packet, uint32_t type);
extern uint32_t TOUCH_Find_sync_ht40(void *packet, uint32_t type);
extern uint32_t TOUCH_Find_sync_ht20(void *packet, uint32_t type);
extern uint32_t KISS_Find_channel(void *packet);
extern uint32_t TOUCH_Deal_with(void *packet, uint32_t type);
extern uint32_t KISS_Deal_with(void *packet, uint32_t type);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* The public symbol receives the incoming RV32 a0 and a1 registers,
   despite the supplied no-argument prototype. */
uint32_t sc_PackCallback_impl(void *packet, uint32_t type)
    __asm__("sc_PackCallback");

uint32_t sc_PackCallback_impl(void *packet, uint32_t type)
{
    if (SnifGlob[16] == 1u)
        return (uint32_t)(uintptr_t)packet;

    uint32_t selection = g_SC_Select;
    if (selection == 3u)
        return sc_pack_handle(packet, type);

    if (SnifGlob[25] != 0u) {
        uint32_t state = *(const alias_u32 *)(SnifGlob + 20);
        if (state == 0u)
            return TOUCH_Deal_with(packet, type);
        if (state == 1u)
            return KISS_Deal_with(packet, type);
        return (uint32_t)(uintptr_t)packet;
    }

    if (type == 3u) {
        uint8_t *bytes = packet;
        if ((*(const alias_u32 *)(bytes + 4) & 0x08000000u) != 0u) {
            alias_u32 *field = (alias_u32 *)(bytes + 44);
            uint32_t word = *field;
            *field = (word & 0xfffff000u) | ((word - 4u) & 0xfffu);
        }
        if (selection == 0u || selection == 2u)
            return TOUCH_Find_sync_ht40(packet, type);
    } else if (type == 2u) {
        if (selection == 0u)
            return TOUCH_Find_sync_ht20(packet, type);
        if (selection == 2u)
            (void)TOUCH_Find_sync_ht20(packet, type);
        if (selection == 1u || selection == 2u)
            return KISS_Find_channel(packet);
    }

    return (uint32_t)(uintptr_t)packet;
}
