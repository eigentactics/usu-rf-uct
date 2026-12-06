/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;

uint32_t r_rwip_hus_2_lpcycles(uint32_t hus)
{
    typedef uint32_t (*conversion_fn)(uint32_t);
    conversion_fn convert = (conversion_fn)r_osi_funcs_p[36];

    if (convert != 0)
        return convert(hus);

    uint32_t numerator = (hus << 14) + UINT32_C(500000);
    return numerator / UINT32_C(1000000);
}
