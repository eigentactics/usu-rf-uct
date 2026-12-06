/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *lld_wl_res_list[12];
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

uint32_t lld_wl_res_rem(uint32_t index)
{
    if (index > 11u) {
        typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
        ((assert_fn)r_plf_funcs_p[3])(index, 0u, "lld.c", 963u);
    }

    void **slot = &lld_wl_res_list[index];
    void *entry = *slot;

    if (entry == 0)
        return 0u;

    /* The original returns the value left in a0 by the release callback. */
    typedef uint32_t (*release_fn)(void *);
    uint32_t result = ((release_fn)r_osi_funcs_p[31])(entry);
    *slot = 0;
    return result;
}
