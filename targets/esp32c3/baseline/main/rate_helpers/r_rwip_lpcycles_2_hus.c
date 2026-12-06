/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_rwip_lpcycles_2_hus(uint32_t lpcycles, uint32_t remainder_addr)
{
    typedef uint32_t (*conversion_fn)(uint32_t, uint32_t);
    typedef void (*assert_fn)(const char *, const char *, int);

    conversion_fn override = (conversion_fn)r_osi_funcs_p[35];
    if (override != 0)
        return override(lpcycles, remainder_addr);

    if (lpcycles > UINT32_C(0x1e847f)) {
        assert_fn report = (assert_fn)r_plf_funcs_p[2];
        /* The contents of .LC0 are not present in the disassembly. */
        report(0, "rwip_driver.c", 509);
    }

    uint32_t *remainder = (uint32_t *)(uintptr_t)remainder_addr;
    uint32_t fraction = lpcycles * UINT32_C(9);
    if (remainder != 0)
        fraction += *remainder;

    uint32_t hus = lpcycles * UINT32_C(61) + (fraction >> 8);
    if (remainder != 0)
        *remainder = fraction & UINT32_C(0xff);

    return hus;
}
