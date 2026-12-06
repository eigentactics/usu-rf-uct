/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_rtp_rule_db[];

uint32_t r_bt_rtp_init(void)
{
    return (uint32_t)(uintptr_t)memset(g_rtp_rule_db, 0, 28);
}
