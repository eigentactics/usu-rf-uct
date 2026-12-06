/*
 * Reconstructed EFR32xG21 RAIL radio clock timing scale programming.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern const volatile uint32_t sli_rail_77815a23ee974b1b058991f6802f3a27;
extern volatile uint32_t sli_rail_9c2a5a1193e307c22559a2580488663c;
extern uint32_t sli_rail_06b1ea13261364007801a74aa7e1e357(int32_t offset);
extern uint32_t sli_rail_91df45e96a2874f76867d6f26ae534a0(uint32_t interval);

void sli_rail_4baddb3f7581dff171ab25f7b0ebdad3(void)
{
    REG32(0xb802006c) = 7;
    const uint64_t scaled_clock = sli_rail_77815a23ee974b1b058991f6802f3a27 >> 3;
    sli_rail_9c2a5a1193e307c22559a2580488663c =
        (uint32_t)(((scaled_clock << 23) + 976562u) / 1953125u);
    REG32(0xb0001f84) = 0u - sli_rail_06b1ea13261364007801a74aa7e1e357(60000);
    const uint32_t interval = sli_rail_91df45e96a2874f76867d6f26ae534a0(1000000);
    if (interval) {
        REG32(0xb0001f5c) = (uint32_t)(((scaled_clock << 7) + (interval >> 1)) / interval);
    }
}
