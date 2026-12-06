/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The RV32 entry point forwards the last call's a0 value unchanged. */
extern uint32_t rw_byte_addr_inc(uint32_t *word_index, uint32_t *byte_index);

static uint32_t read_phy_byte(uint32_t base, uint32_t word_index,
                              uint32_t byte_index)
{
    uint32_t address = base + (word_index << 2);
    uint32_t word = *(const volatile uint32_t *)(uintptr_t)address;
    return (word >> ((byte_index & 3u) << 3)) & 0xffu;
}

uint32_t rw_le_v9_rx_phyinfo(uint32_t descriptor, uint32_t base,
                            uint32_t out0, uint32_t out1,
                            uint32_t out2, uint32_t out3)
{
    uint32_t header =
        *(const volatile uint32_t *)(uintptr_t)(descriptor + 4u);
    uint32_t word_index = (header >> 10) & 63u;
    uint32_t byte_index = (header >> 8) & 3u;

    *(volatile uint32_t *)(uintptr_t)out0 =
        read_phy_byte(base, word_index, byte_index);
    rw_byte_addr_inc(&word_index, &byte_index);

    *(volatile uint32_t *)(uintptr_t)out1 =
        read_phy_byte(base, word_index, byte_index);
    rw_byte_addr_inc(&word_index, &byte_index);

    *(volatile uint32_t *)(uintptr_t)out2 =
        read_phy_byte(base, word_index, byte_index);
    uint32_t result = rw_byte_addr_inc(&word_index, &byte_index);

    *(volatile uint32_t *)(uintptr_t)out3 =
        read_phy_byte(base, word_index, byte_index);

    return result;
}
