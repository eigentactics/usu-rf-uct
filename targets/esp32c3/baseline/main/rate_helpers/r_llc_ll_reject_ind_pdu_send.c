/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef const uint8_t *(*config_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(uint32_t, uint8_t *, uint32_t);

uint32_t r_llc_ll_reject_ind_pdu_send(uint32_t link_id,
                                     uint32_t rejected_opcode,
                                     uint32_t error_code,
                                     uint32_t send_arg)
{
    config_fn get_config = (config_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *config =
        get_config(link_id, rejected_opcode, error_code, send_arg);
    int extended = 0;
    _Alignas(4) uint8_t pdu[3];

    if (link_id < config[13]) {
        const uint8_t *slot = llc_env + 4u * link_id;
        uint32_t addr = (uint32_t)slot[0]
                      | ((uint32_t)slot[1] << 8)
                      | ((uint32_t)slot[2] << 16)
                      | ((uint32_t)slot[3] << 24);

        if (addr != 0) {
            const uint8_t *env = (const uint8_t *)(uintptr_t)addr;
            extended = (env[48] & 4u) != 0;
        }
    }

    if (extended || rejected_opcode > 13u) {
        pdu[0] = 0x11;
        pdu[1] = (uint8_t)rejected_opcode;
        pdu[2] = (uint8_t)error_code;
    } else {
        pdu[0] = 0x0d;
        pdu[1] = (uint8_t)error_code;
    }

    send_fn send_pdu = (send_fn)r_ip_funcs_p[1460 / 4];
    return send_pdu(link_id, pdu, send_arg);
}
