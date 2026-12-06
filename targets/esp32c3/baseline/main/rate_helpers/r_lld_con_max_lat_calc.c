/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;

typedef uint32_t (*platform_assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint32_t rv32_divu(uint32_t numerator, uint32_t denominator)
{
    return denominator ? numerator / denominator : UINT32_MAX;
}

uint32_t r_lld_con_max_lat_calc(uint32_t link_id)
{
    uint32_t result = link_id << 2;
    uint8_t *con = (uint8_t *)(uintptr_t)load_le32(lld_con_env + result);

    if (load_le16(con + 114) == 0)
        return result;

    uint32_t interval = load_le32(con + 100);
    uint32_t budget = 0x7a120u - rv32_divu(0x8e300u, interval);
    uint32_t divisor = load_le16(con + 122)
                     + load_le16((const uint8_t *)p_lld_env + 212);
    uint32_t budget_limit = rv32_divu(budget, divisor) - 1u;

    if (interval >= load_le32(con + 104))
        result = ((platform_assert_fn)r_plf_funcs_p[2])(0, "lld_con.c", 1874);

    interval = load_le32(con + 100);
    uint32_t limit = rv32_divu(load_le32(con + 104), interval) - 1u;
    uint32_t latency = load_le16(con + 114);

    if (latency > limit)
        latency = limit;
    if (latency > budget_limit)
        latency = budget_limit;

    con[114] = (uint8_t)latency;
    con[115] = (uint8_t)(latency >> 8);

    if (latency > 499u)
        return ((platform_assert_fn)r_plf_funcs_p[2])(0, "lld_con.c", 1882);

    return result;
}
