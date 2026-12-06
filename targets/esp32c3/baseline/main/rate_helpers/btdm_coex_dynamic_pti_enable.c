/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_coex_dynamic_pti_en[];

uint32_t btdm_coex_dynamic_pti_enable(uint32_t enable)
{
    s_coex_dynamic_pti_en[0] = (uint8_t)enable;
    return enable;
}
