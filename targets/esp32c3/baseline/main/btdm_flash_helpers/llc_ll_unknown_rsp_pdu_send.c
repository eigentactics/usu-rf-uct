/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_llc_llcp_send(uint32_t link_id, uint8_t *pdu,
                                void *completion);

uint32_t llc_ll_unknown_rsp_pdu_send(uint32_t link_id, uint32_t opcode)
{
    uint8_t pdu[2] = { 0x07, (uint8_t)opcode };

    return r_llc_llcp_send(link_id, pdu, 0);
}
