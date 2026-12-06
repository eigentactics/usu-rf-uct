/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t chip_v7_set_chan(void);

uint32_t RFChannelSel(void)
{
    return chip_v7_set_chan();
}
