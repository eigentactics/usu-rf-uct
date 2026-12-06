/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t r_llm_rx_path_comp_get(void)
{
    const unsigned char *env = p_llm_env;
    uint32_t raw = (uint32_t)env[200] | ((uint32_t)env[201] << 8);

    return (raw ^ UINT32_C(0x8000)) - UINT32_C(0x8000);
}
