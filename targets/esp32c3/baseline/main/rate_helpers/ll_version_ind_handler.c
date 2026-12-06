/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void llc_llcp_version_ind_pdu_send(uint32_t link_id);

typedef uint8_t *env_ptr_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

typedef uint32_t (*proc_query_t)(uint32_t, uint32_t);
typedef void (*proc_continue_t)(uint32_t, uint32_t);

uint32_t ll_version_ind_handler(uint32_t link_id, void *pdu)
{
    uint8_t *env = *(env_ptr_t *)(llc_env + (link_id << 2));
    const volatile uint8_t *ind = pdu;
    volatile uint8_t *state = env;
    volatile halfword_t *flags = (volatile halfword_t *)(state + 66);

    state[56] = ind[1];
    *(volatile halfword_t *)(state + 58) =
        *(const volatile halfword_t *)(ind + 2);
    *(volatile halfword_t *)(state + 60) =
        *(const volatile halfword_t *)(ind + 4);
    *flags = (uint16_t)(*flags | 0x0004u);

    proc_query_t query = (proc_query_t)(uintptr_t)r_ip_funcs_p[1656 / 4];
    if (query(link_id, 0) == 2u) {
        proc_continue_t resume =
            (proc_continue_t)(uintptr_t)r_ip_funcs_p[1576 / 4];
        resume(link_id, 0);
    } else if ((*flags & 0x0008u) == 0u) {
        llc_llcp_version_ind_pdu_send(link_id);
        *flags = (uint16_t)(*flags & 0xfff7u);
    }

    return 0;
}
