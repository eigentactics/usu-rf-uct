/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int __popcountsi2(uint32_t);

uint32_t r_lld_adv_utils_verify_aa(uint32_t aa)
{
    uint32_t upper_transitions = ((aa >> 26) ^ (aa >> 27)) & UINT32_C(0x1f);
    if (__popcountsi2(upper_transitions) <= 1)
        return 0;

    uint32_t diff = aa ^ UINT32_C(0x8e89bed6);
    if ((diff & (diff - UINT32_C(1))) == 0)
        return 0;

    unsigned run = 1;
    unsigned transitions = 0;
    unsigned lower_ones = 0;
    unsigned previous = aa & 1u;

    for (unsigned i = 1; i < 32; ++i) {
        unsigned current = (aa >> i) & 1u;

        lower_ones += previous;
        if (current == previous) {
            ++run;
        } else {
            ++transitions;
            run = 1;
        }

        if (i == 8 && lower_ones <= 2)
            return 0;
        if (i == 16 && transitions > 11)
            return 0;
        if (run == 7)
            return 0;

        previous = current;
    }

    return transitions < 25;
}
