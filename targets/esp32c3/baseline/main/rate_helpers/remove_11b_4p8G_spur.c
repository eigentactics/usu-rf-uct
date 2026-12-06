/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t remove_11b_4p8G_spur(uint32_t enable, uint32_t field_15,
                             uint32_t field_8)
{
    volatile uint32_t *const reg458 = (volatile uint32_t *)(uintptr_t)0x6001c458u;
    volatile uint32_t *const reg454 = (volatile uint32_t *)(uintptr_t)0x6001c454u;
    const uint32_t bits_8 = (field_8 & 0x7fu) << 8;
    const uint32_t bits_15 = (field_15 & 0x0fu) << 15;
    const uint32_t bit_0 = enable & 1u;

    *reg458 = (*reg458 & 0xffff80ffu) | bits_8;
    *reg458 = (*reg458 & 0xfff87fffu) | bits_15;
    *reg458 = *reg458 | 0x00080000u;

    *reg454 = (*reg454 & 0xffff80ffu) | bits_8;
    *reg454 = (*reg454 & 0xfff87fffu) | bits_15;
    *reg454 = *reg454 | 0x00080000u;
    *reg454 = (*reg454 & 0xfffffffeu) | bit_0;

    return bit_0;
}
