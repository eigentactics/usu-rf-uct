/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wDev_SetCurChannel(uint32_t);

void ic_set_current_channel(void *channel)
{
    if (channel != 0)
        (void)wDev_SetCurChannel((uint32_t)(uintptr_t)channel);
}
