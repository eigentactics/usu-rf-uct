/*
 * Reconstructed EFR32xG21 RAIL radio RX buffer controller state configuration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);
extern void sli_rail_1161b5fbd248b16b9006cacb961f2bf2(const uint8_t *state, uint32_t flags);
extern volatile uintptr_t sli_rail_101f4b3f7ec22758e9c3af4867b037bf;

void sli_rail_6281eecc9c4ea6e1ecc523be2e1d48d2(void *configuration)
{
    const uint32_t state = CORE_EnterCritical();
    const uint16_t size = ((const volatile uint16_t *)configuration)[29];
    REG32(0x54004060) = 1;
    if (size) {
        const uint8_t scale = (uint8_t)(25 - __builtin_clz(size));
        const uint32_t buffer = ((const volatile uint32_t *)configuration)[6];
        REG32(0x54004090) = 1;
        REG32(0x54004068) = scale;
        REG32(0x5400406c) = buffer;
        REG32(0x5400408c) = 7;
        REG32(0x540060e0) = 0x50000;
        REG32(0x540050ec) = 0x50000;
        sli_rail_101f4b3f7ec22758e9c3af4867b037bf = 0;
        if (REG32(0xb8020070) & 0x400000) {
            REG32(0xb8022070) = 0x400000;
            const uint32_t flags = ((const volatile uint32_t *)configuration)[37];
            sli_rail_1161b5fbd248b16b9006cacb961f2bf2((const uint8_t *)configuration + 248, flags);
        }
    }
    ((volatile uint32_t *)configuration)[15] = 0x70000;
    CORE_ExitCritical(state);
}
