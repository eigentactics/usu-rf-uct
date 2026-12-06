/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

uint32_t get_iq_est_pwr(void)
{
    ((void (*)(void))g_phyFuns[66])();
    ((void (*)(uint32_t, uint32_t))g_phyFuns[65])(1u, 0x1fffu);

    uint32_t raw = *(volatile const uint32_t *)(uintptr_t)0x60006164u;

    /* Arithmetic right shift by 10, expressed with unsigned operations. */
    return (raw >> 10) | ((0u - (raw >> 31)) << 22);
}
