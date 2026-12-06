/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/rate_control.h"

uint16_t RC_GetAckTime(uint32_t rate)
{
    const struct rc_rate_control *table = our_controls_ptr;

    return table[table[rate].ctrl_rate].ack_time;
}
