/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef void (*assert_handler_t)(int, const char *, int);

static uint16_t adv_properties(const void *params)
{
    const volatile unsigned char *p = params;
    uint16_t low = p[2];
    uint16_t high = p[3];

    return (uint16_t)(low | (high << 8));
}

uint32_t r_llm_adv_con_len_check(void *params, uint32_t len)
{
    if ((adv_properties(params) & 0x10u) != 0u)
        ((assert_handler_t)r_plf_funcs_p[2])(0, "llm_adv.c", 3249);

    if ((adv_properties(params) & 0x01u) == 0u)
        ((assert_handler_t)r_plf_funcs_p[2])(0, "llm_adv.c", 3250);

    uint16_t props = adv_properties(params);
    uint32_t overhead = (props & 0x04u) ? 12u : 6u;
    overhead += (props & 0x40u) ? 4u : 3u;

    uint32_t total = len + overhead;

    /* The original compares the wrapped 32-bit sum as a signed value. */
    return (total > 254u && total < UINT32_C(0x80000000)) ? 18u : 0u;
}
