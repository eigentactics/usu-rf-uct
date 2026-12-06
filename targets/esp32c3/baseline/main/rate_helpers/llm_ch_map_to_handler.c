/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t llm_ch_map_to_handler(void)
{
    void (*handler)(void) = (void (*)(void))r_ip_funcs_p[301];
    handler();
    return 0;
}
