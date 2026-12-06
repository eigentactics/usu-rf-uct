/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/rate_control.h"

uint16_t RC_GetDuration(uint32_t rate, uint32_t length)
{
    /* Rate codes above 7 are OFDM: add the 16 service and 6 tail bits. */
    uint32_t bits = (length << 3) + (rate > 7u ? 22u : 0u);
    uint32_t control = our_controls_ptr[rate].duration_factor;
    uint32_t duration;

    if (bits < 0x4000u) {
        duration = (bits * control + 0x3ffffu) >> 18;
    } else {
        uint32_t control_hi = (control >> 9) & 0xffffu;
        uint32_t control_lo = control & 0x1ffu;
        uint32_t bits_hi = bits >> 9;
        uint32_t bits_lo = bits & 0x1feu;
        uint32_t sum = ((bits_hi * control_lo + control_hi * bits_lo) << 9)
                     + control_lo * bits_lo + 0x3ffffu;

        /* Emulate RV32 SRAI by 18 using unsigned arithmetic. */
        uint32_t shifted = (sum >> 18)
                         | ((0u - (sum >> 31)) << 14);
        duration = bits_hi * control_hi + shifted;
    }

    /* OFDM durations round up to whole 4 us symbols. */
    if (rate > 7u)
        duration = (duration + 3u) & ~UINT32_C(3);

    return (uint16_t)duration;
}
