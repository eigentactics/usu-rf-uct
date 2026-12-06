/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_bufflk_start;

static uint32_t read_rx_base(void)
{
    return *(volatile uint32_t *)&RX_bufflk_start;
}

static void write_word(uint32_t address, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)address = value;
}

uint32_t rx_buffer_init(void *buffer, void *length_arg)
{
    const uint32_t buffer_address = (uint32_t)(uintptr_t)buffer;
    const uint32_t length = (uint32_t)(uintptr_t)length_arg;
    const uint32_t count = length <= 511u ? 1u : length >> 8;
    uint32_t last = 0;

    for (uint32_t i = 0; ; ++i) {
        uint32_t base = read_rx_base();

        if (i == count) {
            write_word(last + 8u, base);
            base = read_rx_base();
            write_word(0x60033088u, base);
            write_word(0x60033084u, 0x80000000u);
            return buffer_address;
        }

        const uint32_t offset = i * 12u;
        write_word(base + offset, 0x80000100u);

        base = read_rx_base();
        write_word(base + offset + 4u, buffer_address + (i << 8));

        base = read_rx_base();
        write_word(base + offset + 8u, base + offset + 12u);

        last = read_rx_base() + offset;
    }
}
