/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t r_llm_dev_list_empty_entry(void)
{
    const unsigned char *env = p_llm_env;
    uint32_t index;

    for (index = 0; index < 12; ++index) {
        if ((env[45 + 10 * index] & 1u) == 0)
            break;
    }

    return index;
}
