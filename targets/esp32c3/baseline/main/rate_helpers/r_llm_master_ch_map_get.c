/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t r_llm_master_ch_map_get(void)
{
    return (uint32_t)(uintptr_t)p_llm_env + UINT32_C(29);
}
