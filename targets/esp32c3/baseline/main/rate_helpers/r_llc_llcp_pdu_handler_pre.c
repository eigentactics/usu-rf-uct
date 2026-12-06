/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ll_connection_param_req_handler_pre(uint32_t, uint32_t);
extern uint32_t ll_connection_param_rsp_param_handler_pre(uint32_t, uint32_t);

uint32_t r_llc_llcp_pdu_handler_pre(uint32_t arg0, uint32_t arg1)
{
    const unsigned char *pdu = (const unsigned char *)(uintptr_t)arg1;

    switch (pdu[0]) {
    case 15:
        return ll_connection_param_req_handler_pre(arg0, arg1);
    case 16:
        return ll_connection_param_rsp_param_handler_pre(arg0, arg1);
    default:
        return 0;
    }
}
