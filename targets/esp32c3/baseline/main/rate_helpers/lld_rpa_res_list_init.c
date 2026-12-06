/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t lld_rpa_res_list[130];

uint32_t lld_rpa_res_list_init(void)
{
    return (uint32_t)(uintptr_t)memset(lld_rpa_res_list, 0,
                                      sizeof lld_rpa_res_list);
}
