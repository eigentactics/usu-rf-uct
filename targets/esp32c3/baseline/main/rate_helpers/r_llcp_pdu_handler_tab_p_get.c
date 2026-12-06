/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llcp_pdu_handler[];

uint32_t r_llcp_pdu_handler_tab_p_get(void)
{
    return (uint32_t)(uintptr_t)llcp_pdu_handler;
}
