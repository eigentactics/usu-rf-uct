/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t r_llm_tx_path_comp_get(void)
{
    const unsigned char *env = p_llm_env;
    uint32_t value = (uint32_t)env[202] | ((uint32_t)env[203] << 8);

    return (value ^ UINT32_C(0x8000)) - UINT32_C(0x8000);
}
