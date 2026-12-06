/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;

uint32_t llm_new_host_class_to_handler(void)
{
    ((unsigned char *)p_llm_env)[35] = 0;
    return 0;
}
