/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t llm_is_pal_empty(void)
{
    const uint8_t *env = p_llm_env;

    for (unsigned int i = 0; i < 12; ++i) {
        if ((env[45 + 10 * i] & 0x04u) != 0)
            return 0;
    }

    return 1;
}
