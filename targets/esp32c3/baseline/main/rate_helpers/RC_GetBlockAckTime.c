/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/rate_control.h"

extern uint16_t RC_GetDuration(uint32_t, uint32_t);

uint16_t RC_GetBlockAckTime(uint32_t index)
{
    uint32_t rate = our_controls_ptr[index].ctrl_rate;
    uint32_t overhead;

    if (rate <= 4u)
        overhead = 202u;
    else if (rate <= 7u)
        overhead = 106u;
    else if (rate == 41u || rate == 42u)
        overhead = 304u;
    else if (rate <= 15u)
        overhead = 36u;
    else
        overhead = 52u;

    /* A compressed BlockAck frame is 30 bytes. */
    return (uint16_t)(RC_GetDuration(rate, 30u) + overhead);
}
