/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t * __attribute__((__may_alias__)) llc_env_slot_t;

typedef const uint8_t *(*get_config_fn)(void *, void *, uint32_t);
typedef uint32_t (*get_operation_fn)(uint32_t, uint32_t);
typedef void (*register_operation_fn)(uint32_t, uint32_t, void *);
typedef void (*start_operation_fn)(uint32_t, uint32_t);
typedef void (*report_features_fn)(uint32_t, uint32_t, uint8_t *);

uint32_t llc_op_feats_exch_ind_handler(void *arg0, void *param, uint32_t task)
{
    const uint32_t link_id = task >> 8;
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])(arg0, param, task);
    const uint8_t *ind = param;

    if (link_id < config[13]) {
        uint8_t *env = ((const llc_env_slot_t *)(const void *)llc_env)[link_id];

        if (env != 0 && (env[68] & 3u) != 3u) {
            if (((get_operation_fn)r_ip_funcs_p[414])(link_id, 0) != 0)
                return 2;

            ((register_operation_fn)r_ip_funcs_p[415])(link_id, 0, param);
            ((start_operation_fn)r_ip_funcs_p[364])(link_id, 0);
            return 1;
        }
    }

    if (ind[8] != 0) {
        uint8_t *env = ((const llc_env_slot_t *)(const void *)llc_env)[link_id];
        ((report_features_fn)r_ip_funcs_p[363])(link_id, env[70], env + 48);
    }

    return 0;
}
