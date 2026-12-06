/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t adv_itf_version_is_legacy(void)
{
    const unsigned char *env = p_llm_env;
    return env != 0 && env[215] == 1;
}
