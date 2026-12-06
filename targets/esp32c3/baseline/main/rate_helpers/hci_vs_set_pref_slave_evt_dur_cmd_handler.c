/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef const uint8_t *(*get_config_fn)(void *, void *, uint32_t);
typedef void (*set_event_duration_fn)(void *, uint32_t, uint32_t);
typedef void (*send_command_complete_fn)(void *, uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t hci_vs_set_pref_slave_evt_dur_cmd_handler(void *link,
                                                  void *params,
                                                  uint32_t opcode)
{
    const uint8_t *config =
        ((get_config_fn)r_plf_funcs_p[56 / 4])(link, params, opcode);
    uintptr_t link_id = (uintptr_t)link;
    uint32_t status = 12;

    if (link_id < config[13]) {
        uintptr_t env_addr = load_le32(llc_env + 4 * link_id);

        if (env_addr != 0 &&
            (((const uint8_t *)env_addr)[68] & 3u) != 3u) {
            const uint8_t *p = params;
            uint32_t duration = (uint32_t)p[2] | ((uint32_t)p[3] << 8);
            uint32_t enabled = p[4] != 0;

            ((set_event_duration_fn)r_ip_funcs_p[896 / 4])(
                link, duration, enabled);
            status = 0;
        }
    }

    ((send_command_complete_fn)r_ip_funcs_p[1584 / 4])(link, opcode, status);
    return 0;
}
