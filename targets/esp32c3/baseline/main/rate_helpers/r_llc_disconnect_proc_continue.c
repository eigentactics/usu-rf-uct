/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void llc_ll_terminate_ind_pdu_send(uint32_t, uint32_t);

typedef uint32_t (*word_fn1)(uint32_t);
typedef uint32_t (*word_fn2)(uint32_t, uint32_t);
typedef uint32_t (*word_fn3)(uint32_t, uint32_t, uint32_t);
typedef void (*void_fn3)(uint32_t, uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define IP_FN(offset, type) ((type)r_ip_funcs_p[(offset) / 4u])

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_llc_disconnect_proc_continue(uint32_t link_id, uint32_t status)
{
    uint32_t proc_addr = IP_FN(1652, word_fn2)(link_id, 0);
    uint8_t *env = (uint8_t *)(uintptr_t)
        load_le32(llc_env + (link_id << 2));

    if (status == 0) {
        uint32_t state = IP_FN(1664, word_fn1)(proc_addr);
        const uint8_t *proc = (const uint8_t *)(uintptr_t)proc_addr;

        switch (state) {
        case 0:
            IP_FN(1636, void_fn3)(link_id, 2, 3);
            env[71] = proc[9];
            IP_FN(1676, word_fn3)(link_id, 1, 0);
            env[70] = proc[9];
            llc_ll_terminate_ind_pdu_send(link_id, proc[8]);
            IP_FN(1668, void_fn3)(proc_addr, link_id, 1);
            IP_FN(1672, void_fn3)(link_id, 0, 0);
            return IP_FN(1676, word_fn3)(link_id, 0, 1);

        case 1:
            IP_FN(1372, void_fn3)(link_id, proc[9], 1);
            break;

        default: {
            assert_fn report = (assert_fn)r_plf_funcs_p[12u / 4u];
            uint32_t reported_state = IP_FN(1664, word_fn1)(proc_addr);
            report(link_id, reported_state, "llc_disconnect.c", 194);
            break;
        }
        }
    }

    return IP_FN(1680, word_fn2)(link_id, 0);
}
