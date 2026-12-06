/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/rate_control.h"

uint8_t RC_GetAckRate(uint32_t rate)
{
    return our_controls_ptr[rate].ctrl_rate;
}
