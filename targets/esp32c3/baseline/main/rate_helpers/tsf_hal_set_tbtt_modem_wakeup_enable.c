/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int tsf_hal_set_tbtt_modem_wakeup_enable(uint32_t value)
{
    return value < 4u ? 0 : -1;
}
