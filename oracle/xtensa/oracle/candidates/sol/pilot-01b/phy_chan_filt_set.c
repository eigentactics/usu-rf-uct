/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t phy_chan_filt_set(uint32_t filter, uint32_t mode)
{
    volatile uint32_t *const first = (volatile uint32_t *)(uintptr_t)0x6001cd04u;
    volatile uint32_t *const second = (volatile uint32_t *)(uintptr_t)0x6001cd08u;
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x6001c074u;
    const uint32_t filter_bit = 1u << 28;
    const uint32_t mode_bit = 1u << 13;

    filter &= 0xffu;
    if (filter != 0) {
        *first &= ~filter_bit;
        *second &= ~filter_bit;
    } else {
        *first |= filter_bit;
        *second |= filter_bit;
        *second &= ~7u;
        *first &= ~7u;
    }

    if ((mode & 0xffu) != 0)
        *control &= ~mode_bit;
    else
        *control |= mode_bit;

    return filter;
}
