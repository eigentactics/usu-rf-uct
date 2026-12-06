/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t BcnInterval;
extern uint32_t BcnSendTick;
extern uint64_t hal_get_tsf_time(uint8_t);

uint32_t wDev_Get_Next_TBTT(void)
{
    uint32_t remaining;

    do {
        uint32_t next = BcnSendTick + BcnInterval;
        BcnSendTick = next;
        remaining = next - (uint32_t)hal_get_tsf_time(1);
    } while (remaining > BcnInterval);

    return remaining / 1000u + 1u;
}
