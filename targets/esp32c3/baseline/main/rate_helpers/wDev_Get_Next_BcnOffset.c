/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t BcnInterval;
extern uint32_t BcnSendTick;
extern uint64_t hal_get_tsf_time(uint8_t);

uint32_t wDev_Get_Next_BcnOffset(void)
{
    const volatile uint32_t *interval = &BcnInterval;
    uint32_t next = BcnSendTick;
    uint32_t offset;

    do {
        next += *interval;
        uint32_t now = (uint32_t)hal_get_tsf_time(1);
        offset = next - now;
    } while (offset > *interval);

    return offset / 1000u + 1u;
}
