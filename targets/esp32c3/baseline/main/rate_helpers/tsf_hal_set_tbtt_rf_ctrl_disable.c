/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int tsf_hal_set_tbtt_rf_ctrl_disable(uint32_t index)
{
    return index < 4u ? 0 : -1;
}
