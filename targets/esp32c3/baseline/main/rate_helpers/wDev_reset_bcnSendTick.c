/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t BcnSendTick;

void wDev_reset_bcnSendTick(void)
{
    BcnSendTick = 0;
}
