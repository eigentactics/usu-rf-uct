/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_lld_hw_cca_isr(uint32_t, uint32_t, uint32_t);

typedef const uint8_t *(*platform_query_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*cca_isr_fn)(int32_t, uint32_t, uint32_t);

uint32_t r_lld_hw_cca_isr_eco(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    platform_query_fn query = (platform_query_fn)r_plf_funcs_p[60];
    const uint8_t *info = query(arg0, arg1, arg2);

    if (info[25] == 2) {
        cca_isr_fn handler = (cca_isr_fn)r_ip_funcs_p[625];
        int32_t low_byte = (int32_t)(arg0 & 0xffu);

        if (low_byte >= 128)
            low_byte -= 256;

        return handler(low_byte, arg1, arg2);
    }

    return r_lld_hw_cca_isr(arg0, arg1, arg2);
}
