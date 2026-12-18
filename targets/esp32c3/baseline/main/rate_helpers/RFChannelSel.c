/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t chip_v7_set_chan(uint32_t channel, uint32_t bandwidth);

/* Retail tail-calls with a0/a1 unchanged: both arguments pass through as full registers. */
uint32_t RFChannelSel(uint32_t channel, uint32_t bandwidth)
{
    return chip_v7_set_chan(channel, bandwidth);
}
