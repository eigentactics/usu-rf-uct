/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void llc_ll_unknown_rsp_pdu_send(uint32_t a0, uint32_t a1);

uint32_t r_llc_ll_unknown_ind_handler(uint32_t a0, uint32_t a1)
{
    llc_ll_unknown_rsp_pdu_send(a0, a1);
    return 0;
}
