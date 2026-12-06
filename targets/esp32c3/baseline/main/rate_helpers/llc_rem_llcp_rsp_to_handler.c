/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t llc_loc_llcp_rsp_to_handler(uint32_t a0, uint32_t a1, uint32_t a2);

uint32_t llc_rem_llcp_rsp_to_handler(uint32_t a0, uint32_t a1, uint32_t a2)
{
    return llc_loc_llcp_rsp_to_handler(a0, a1, a2);
}
