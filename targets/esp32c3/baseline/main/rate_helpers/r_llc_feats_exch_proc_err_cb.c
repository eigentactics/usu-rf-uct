/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *(*platform_config_fn)(void);
typedef uint32_t (*feature_continue_fn)(void *, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t r_llc_feats_exch_proc_err_cb(void *link, uint32_t error_type,
                                     void *error_data)
{
    const uint8_t *data = error_data;
    const uintptr_t link_id = (uintptr_t)link;
    uint32_t status;

    switch (error_type) {
    case 0:
        status = data[0];
        break;
    case 1:
        if (data[1] != 14)
            return (uint32_t)link_id;
        status = 26;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] != 14)
            return (uint32_t)link_id;
        status = data[2];
        break;
    default:
        return (uint32_t)link_id;
    }

    if (status == 0)
        return (uint32_t)link_id;

    if (status == 26) {
        const uint8_t *config = ((platform_config_fn)r_plf_funcs_p[14])();

        if (link_id < config[13]) {
            uintptr_t env_addr = load_le32(llc_env + 4u * link_id);

            if (env_addr != 0) {
                uint8_t *env = (uint8_t *)env_addr;
                env[48] = (uint8_t)(env[48] & 0xf7u);
            }
        }
    }

    return ((feature_continue_fn)r_ip_funcs_p[364])(link, status);
}
