/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t r_llm_le_evt_mask_check(uint32_t event)
{
    const unsigned char *mask = p_llm_env;
    return ((uint32_t)mask[event >> 3] >> (event & 7u)) & 1u;
}
