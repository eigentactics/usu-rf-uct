/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t CHANGE_CH_FREQ;

uint32_t esp_smartconfig_fast_mode_local(uint32_t enabled)
{
    *(unsigned char *)&CHANGE_CH_FREQ = enabled ? 50u : 100u;
    return 0;
}
