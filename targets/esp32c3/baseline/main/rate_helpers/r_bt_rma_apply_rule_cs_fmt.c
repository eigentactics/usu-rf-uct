/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rma_rule_db[];
extern void **r_modules_funcs_p;

uint32_t r_bt_rma_apply_rule_cs_fmt(uint32_t format, void *first, void *second)
{
    if (g_rma_rule_db[1] == 0)
        return 0;

    /* The original indirect call leaves all three argument registers intact. */
    typedef uint32_t (*lookup_fn)(uint32_t, void *, void *);
    lookup_fn lookup = (lookup_fn)r_modules_funcs_p[524 / 4];
    uint32_t index = lookup(format, first, second);

    if (index == 14)
        return 0;

    uint8_t rule = g_rma_rule_db[index + 2];
    if ((rule & 0x80u) == 0)
        return 0;

    if (first != 0)
        *(unsigned char *)first = (rule >> 2) & 3u;
    if (second != 0)
        *(unsigned char *)second = rule & 3u;

    return 1;
}
