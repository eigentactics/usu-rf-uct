/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint32_t config_address(void)
{
    return (uint32_t)(uintptr_t)*(void *volatile *)&g_config_data;
}

uint32_t sc_decode_data_part_0(uint32_t, uint32_t, uint32_t, uint32_t)
    __asm__("sc_decode_data.part.0");

uint32_t sc_decode_data_part_0(uint32_t block, uint32_t group,
                               uint32_t output, uint32_t direct_last)
{
    const uint32_t base = block * UINT32_C(312);
    const uint32_t last = (uint8_t)(group << 3);
    uint32_t index = (uint8_t)((group << 3) - UINT32_C(7));
    uint8_t bit = 0;

    for (; index <= last; ++index) {
        const uint32_t offset = ((base + index) << 2) + UINT32_C(40);
        const uint32_t entry = config_address() + offset;

        if (*(const volatile uint8_t *)(uintptr_t)(entry + UINT32_C(2)) == 0)
            return 0;

        const uint16_t value = *(const volatile alias_u16 *)(uintptr_t)entry;
        if (direct_last != 0 && index == last) {
            *(volatile uint8_t *)(uintptr_t)(output + UINT32_C(6)) =
                (uint8_t)(value & 63u);
        } else {
            for (uint32_t i = 0; i < 6; ++i) {
                const uint32_t address = config_address() + offset;
                const uint32_t word =
                    *(const volatile alias_u16 *)(uintptr_t)address;
                volatile uint8_t *const dst =
                    (volatile uint8_t *)(uintptr_t)(output + UINT32_C(5) - i);
                const uint32_t mask = ((word >> i) & 1u) << (bit & 31u);
                *dst = (uint8_t)(*dst | mask);
            }
            ++bit;
        }
    }
    return 1;
}
