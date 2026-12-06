/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_llm_plan_elt_get(uint32_t index)
{
    const unsigned char *env = p_llm_env;
    uint32_t base = *(const alias_u32 *)(env + 8);

    return base + index * UINT32_C(68) + UINT32_C(12);
}
