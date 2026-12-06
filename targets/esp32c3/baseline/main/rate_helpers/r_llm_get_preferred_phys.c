/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t r_llm_get_preferred_phys(uint32_t tx_out, uint32_t rx_out)
{
    const unsigned char *env = p_llm_env;
    *(unsigned char *)(uintptr_t)tx_out = env[162];

    env = p_llm_env;
    *(unsigned char *)(uintptr_t)rx_out = env[163];

    return tx_out;
}
