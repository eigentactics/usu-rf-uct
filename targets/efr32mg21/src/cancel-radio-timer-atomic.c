/*
 * Reconstructed EFR32xG21 RAIL atomic protocol timer cancellation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_46d4d880bf0f8a99b62c3197578ec82f(void *timer);
extern uint32_t sli_rail_1df40cba4c05737196028c0eb242c896(void *timer);

uint32_t sli_rail_6ee1adb97b9565416c32b15bc8622e24(void *timer)
{
    uint32_t state = CORE_EnterAtomic();
    sli_rail_46d4d880bf0f8a99b62c3197578ec82f(timer);
    uint32_t status = sli_rail_1df40cba4c05737196028c0eb242c896(timer);
    CORE_ExitAtomic(state);
    return status;
}
