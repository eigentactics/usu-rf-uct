/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint8_t *llc_env_ptr_t __attribute__((__may_alias__));
typedef uint16_t llc_flags_t __attribute__((__may_alias__));

typedef const uint8_t *(*plf_config_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*ip_query_fn)(uint32_t, uint32_t);
typedef uint8_t *(*ip_proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*ip_proc_state_fn)(const uint8_t *);
typedef void (*ip_call2_fn)(uint32_t, uint32_t);
typedef void (*ip_call3_fn)(uint32_t, uint32_t, uint32_t);

uint32_t f_hci_le_ltk_req_neg_reply_cmd_handler(void *arg0,
                                              uint32_t arg1,
                                              uint32_t arg2)
{
    const uint32_t link_id = (uint32_t)(uintptr_t)arg0;
    const uint8_t *config =
        ((plf_config_fn)r_plf_funcs_p[56 / 4])(arg0, arg1, arg2);
    uint32_t status = 12;

    if (link_id < config[13]) {
        llc_env_ptr_t *slot =
            (llc_env_ptr_t *)(void *)(llc_env + 4u * link_id);
        uint8_t *env = *slot;

        if (env != 0 && (env[68] & 3u) != 3u &&
            ((ip_query_fn)r_ip_funcs_p[1656 / 4])(link_id, 1) == 3u) {
            uint8_t *proc =
                ((ip_proc_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 1);

            if (((ip_proc_state_fn)r_ip_funcs_p[1664 / 4])(proc) == 14u) {
                if (proc[58] != 0) {
                    ((ip_call2_fn)r_ip_funcs_p[1680 / 4])(link_id, 1);

                    env = *slot;
                    llc_flags_t *flags =
                        (llc_flags_t *)(void *)(env + 66);
                    *flags = (uint16_t)(*flags & 0xfdffu);

                    ((ip_call2_fn)r_ip_funcs_p[1392 / 4])(link_id, 6);
                } else {
                    ((ip_call3_fn)r_ip_funcs_p[1436 / 4])(link_id, 14, 6);
                }
                status = 0;
            }
        }
    }

    ((ip_call3_fn)r_ip_funcs_p[1584 / 4])(link_id, arg2, status);
    return 0;
}
