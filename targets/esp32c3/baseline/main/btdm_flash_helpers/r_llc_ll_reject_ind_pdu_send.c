/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const volatile uint8_t *r_sdk_config_get_opts(void);
extern const volatile uint8_t *volatile llc_env[];
extern uint32_t r_llc_llcp_send(uint32_t link_id, uint8_t *pdu,
                                uintptr_t send_arg);

uint32_t r_llc_ll_reject_ind_pdu_send(uint32_t link_id,
                                      uint32_t rejected_opcode,
                                      uint32_t error_code,
                                      uintptr_t send_arg)
{
    const volatile uint8_t *opts = r_sdk_config_get_opts();
    uint8_t link_count = opts[13];
    unsigned extended = 0;
    _Alignas(4) uint8_t pdu[4];

    if (link_id < link_count) {
        const volatile uint8_t *env = llc_env[link_id];
        if (env != 0)
            extended = (env[48] >> 2) & 1u;
    }

    if (extended || rejected_opcode > 13u) {
        pdu[0] = 0x11;
        pdu[2] = (uint8_t)error_code;
        pdu[1] = (uint8_t)rejected_opcode;
    } else {
        pdu[0] = 0x0d;
        pdu[1] = (uint8_t)error_code;
    }

    return r_llc_llcp_send(link_id, pdu, send_arg);
}
