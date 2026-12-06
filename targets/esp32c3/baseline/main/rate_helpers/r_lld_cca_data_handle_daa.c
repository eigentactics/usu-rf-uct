/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;

uint32_t r_lld_cca_data_handle_daa(uint32_t sample, uint32_t index)
{
    uint32_t env = p_lld_cca;
    uint32_t table = *(const volatile uint32_t *)(uintptr_t)(env + 40u);
    uint16_t control = *(const volatile uint16_t *)(uintptr_t)(env + 4u);
    uint32_t entry = table + 12u * index;
    volatile uint8_t *flags = (volatile uint8_t *)(uintptr_t)entry;
    uint8_t status = *flags;

    if (((control & 2u) != 0u && (status & 0x20u) != 0u) ||
        (status & 0x0cu) != 0u)
        return sample;

    if ((control & 1u) != 0u) {
        volatile uint16_t *sum = (volatile uint16_t *)(uintptr_t)(env + 10u);
        volatile uint8_t *count = (volatile uint8_t *)(uintptr_t)(env + 12u);
        *sum = (uint16_t)((uint32_t)*sum + sample);
        *count = (uint8_t)(*count + 1u);
    } else {
        *(volatile uint8_t *)(uintptr_t)(entry + 1u) = (uint8_t)sample;
        int8_t threshold = *(const volatile int8_t *)(uintptr_t)(env + 7u);

        if ((int32_t)threshold < (int32_t)sample) {
            status |= 2u;
        } else {
            *(volatile uint8_t *)(uintptr_t)(entry + 8u) = 0;
            status = (uint8_t)((status & ~2u) | 9u);
        }
        *flags = status;
    }

    return sample;
}
