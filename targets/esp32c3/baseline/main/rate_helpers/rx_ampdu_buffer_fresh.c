/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_bufflk_start;

static uint32_t load_rx_bufflk_start(void)
{
    return *(volatile uint32_t *)&RX_bufflk_start;
}

static void store_word(uint32_t address, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)address = value;
}

uint32_t rx_ampdu_buffer_fresh(void *buffer, void *size_arg)
{
    const uint32_t buffer_addr = (uint32_t)(uintptr_t)buffer;
    const uint32_t size = (uint32_t)(uintptr_t)size_arg;
    const uint32_t count = size <= 511u ? 1u : size >> 8;
    uint32_t last = 0;

    for (uint32_t i = 0; ; ++i) {
        uint32_t base = load_rx_bufflk_start();
        if (i == count) {
            store_word(last + 8u, base);
            return buffer_addr;
        }

        const uint32_t offset = 12u * i;
        store_word(base + offset, UINT32_C(0x80100100));

        base = load_rx_bufflk_start();
        store_word(base + offset + 4u, buffer_addr + (i << 8));

        base = load_rx_bufflk_start();
        store_word(base + offset + 8u, base + offset + 12u);

        last = load_rx_bufflk_start() + offset;
    }
}
