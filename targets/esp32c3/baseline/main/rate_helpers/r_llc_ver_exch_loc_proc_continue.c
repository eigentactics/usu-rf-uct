/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void llc_llcp_version_ind_pdu_send(uint32_t link_id);

typedef uint32_t llc_word_t __attribute__((__may_alias__));
typedef uint16_t llc_halfword_t __attribute__((__may_alias__));

typedef uint32_t (*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*proc_state_get_fn)(uint32_t);
typedef void (*proc_state_set_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*proc_timer_set_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*proc_unregister_fn)(uint32_t, uint32_t);
typedef void (*version_info_send_fn)(uint32_t, uint32_t, uint8_t *);
typedef void (*diagnostic_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_ver_exch_loc_proc_continue(uint32_t link_id, uint32_t status)
{
    uint8_t *env = (uint8_t *)(uintptr_t)
        *(const llc_word_t *)(llc_env + (link_id << 2));
    uint32_t proc = ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 0);
    uint32_t state = ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);

    switch (state) {
    case 0: {
        volatile llc_halfword_t *flags =
            (volatile llc_halfword_t *)(env + 66);

        if ((*flags & 4u) == 0) {
            llc_llcp_version_ind_pdu_send(link_id);
            *flags = (uint16_t)(*flags | 8u);
            ((proc_state_set_fn)r_ip_funcs_p[1668 / 4])(proc, link_id, 1);
            return ((proc_timer_set_fn)r_ip_funcs_p[1676 / 4])(link_id, 0, 1);
        }
        break;
    }
    case 1:
        (void)((proc_timer_set_fn)r_ip_funcs_p[1676 / 4])(link_id, 0, 0);
        break;
    default: {
        diagnostic_fn diagnostic = (diagnostic_fn)r_plf_funcs_p[12 / 4];
        uint32_t reported_state =
            ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);

        diagnostic(link_id, reported_state, "llc_ver_exch.c", 191);
        status = 31;
        break;
    }
    }

    if (((const uint8_t *)(uintptr_t)proc)[8] != 0) {
        ((version_info_send_fn)r_ip_funcs_p[1572 / 4])(link_id, status, env + 56);
        env[69] = (uint8_t)(env[69] & 0xfdu);
    }

    return ((proc_unregister_fn)r_ip_funcs_p[1680 / 4])(link_id, 0);
}
