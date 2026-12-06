/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void llc_ll_ping_req_pdu_send(uint32_t link_id);

typedef uint32_t (*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*proc_state_get_fn)(uint32_t);
typedef uint32_t (*proc_state_set_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*proc_unregister_fn)(uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_le_ping_proc_continue(uint32_t link_id, uint32_t expected_state)
{
    uint32_t proc = ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 0);

    if (((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc) == expected_state) {
        uint32_t state = ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);

        if (state == 0) {
            llc_ll_ping_req_pdu_send(link_id);
            return ((proc_state_set_fn)r_ip_funcs_p[1676 / 4])(link_id, 0, 1);
        }

        if (state != 1) {
            assert_fn report = (assert_fn)r_plf_funcs_p[12 / 4];
            uint32_t reported_state =
                ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);
            return report(link_id, reported_state, "llc_le_ping.c", 245);
        }
    }

    ((proc_state_set_fn)r_ip_funcs_p[1676 / 4])(link_id, 0, 0);
    return ((proc_unregister_fn)r_ip_funcs_p[1680 / 4])(link_id, 0);
}
