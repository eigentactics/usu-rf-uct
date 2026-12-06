/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_le_scan_duplicate_option;

uint32_t r_llm_le_scan_duplicate_opt_get(void)
{
    return p_le_scan_duplicate_option;
}
