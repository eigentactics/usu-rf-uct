/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t g_initor_evt_end_abort;

uint32_t r_lld_init_evt_end_type_get(void)
{
    uint32_t (*check)(void) = (uint32_t (*)(void))r_ip_funcs_p[497];

    if (check() == 0)
        return 0;

    return g_initor_evt_end_abort;
}
