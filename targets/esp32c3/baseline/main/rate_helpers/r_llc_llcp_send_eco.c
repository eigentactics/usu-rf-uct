/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern volatile uint16_t llc_enc_state[2];

extern void llc_llcp_conn_update_ind_ack(uint32_t);
extern void llc_llcp_phy_update_ind_ack(uint32_t);
extern uint32_t r_llc_llcp_send(uint32_t, uint32_t, uintptr_t);

typedef const uint8_t *(*plf_lookup_fn)(uint32_t, uint32_t, uintptr_t);
typedef void (*plf_assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_llc_llcp_send_eco(uint32_t link_id, uint32_t pdu_addr)
{
    register uint32_t entry_a0 __asm__("a0") = link_id;
    register uint32_t entry_a1 __asm__("a1") = pdu_addr;
    register uintptr_t entry_a2 __asm__("a2");

    /*
     * The binary forwards the incoming a2 for opcodes without an
     * overriding callback, even though the public prototype has two arguments.
     */
    __asm__ volatile ("" : "=&r"(entry_a2)
                         : "r"(entry_a0), "r"(entry_a1)
                         : "memory");
    uintptr_t callback = entry_a2;

    switch (*(const uint8_t *)(uintptr_t)pdu_addr) {
    case 0:
        callback = (uintptr_t)&llc_llcp_conn_update_ind_ack;
        break;

    case 1:
        callback = (uintptr_t)r_ip_funcs_p[573];
        break;

    case 24: {
        callback = (uintptr_t)&llc_llcp_phy_update_ind_ack;
        plf_lookup_fn lookup = (plf_lookup_fn)r_plf_funcs_p[60];
        const uint8_t *entry = lookup(link_id, pdu_addr, callback == 0
                                      ? 0 : (uintptr_t)entry_a2);
        if (entry[24] == 0) {
            plf_assert_fn report = (plf_assert_fn)r_plf_funcs_p[2];
            report(0, "llc_llcp.c", 501);
        }
        break;
    }

    case 6:
        llc_enc_state[1] = (uint16_t)(llc_enc_state[1] |
                                     (UINT32_C(1) << (link_id & 31u)));
        break;

    default:
        break;
    }

    return r_llc_llcp_send(link_id, pdu_addr, callback);
}
