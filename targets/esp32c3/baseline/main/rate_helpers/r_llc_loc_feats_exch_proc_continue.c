/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* Bind this reference to the existing helper in llc_feat_exch.o. */
extern void llc_ll_feature_req_pdu_send(uint32_t link_id);

typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*proc_state_get_fn)(uint8_t *);
typedef void (*proc_state_set_fn)(uint8_t *, uint32_t, uint32_t);
typedef uint32_t (*proc_timer_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*proc_finish_fn)(uint32_t, uint32_t);
typedef void (*hci_feats_info_fn)(uint32_t, uint32_t, uint8_t *);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_loc_feats_exch_proc_continue(uint32_t link_id, uint32_t status)
{
    uint32_t env_addr;
    __builtin_memcpy(&env_addr, llc_env + (link_id << 2), sizeof env_addr);
    uint8_t *env = (uint8_t *)(uintptr_t)env_addr;

    uint8_t *proc = ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 0);
    uint32_t state = ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);

    switch (state) {
    case 0: {
        uint16_t flags;
        __builtin_memcpy(&flags, env + 66, sizeof flags);
        if ((flags & 0x80u) == 0) {
            llc_ll_feature_req_pdu_send(link_id);
            ((proc_state_set_fn)r_ip_funcs_p[1668 / 4])(proc, link_id, 1);
            return ((proc_timer_fn)r_ip_funcs_p[1676 / 4])(link_id, 0, 1);
        }
        break;
    }
    case 1:
        ((proc_timer_fn)r_ip_funcs_p[1676 / 4])(link_id, 0, 0);
        break;
    default: {
        assert_fn report = (assert_fn)r_plf_funcs_p[12 / 4];
        uint32_t reported_state =
            ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);
        report(link_id, reported_state, "llc_feat_exch.c", 260);
        status = 31;
        break;
    }
    }

    if (proc[8] != 0) {
        ((hci_feats_info_fn)r_ip_funcs_p[1452 / 4])(link_id, status, env + 48);
        env[69] &= 0xfbu;
    }

    return ((proc_finish_fn)r_ip_funcs_p[1680 / 4])(link_id, 0);
}
