/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

uint32_t hci_le_rem_con_param_req_neg_reply_cmd_handler(
    void *arg0, uint32_t arg1, uint32_t arg2)
{
    typedef const uint8_t *(*get_config_fn)(void);
    typedef void *(*get_proc_fn)(uint32_t, uint32_t);
    typedef void (*notify_proc_fn)(uint32_t, uint32_t, uint32_t);
    typedef void (*send_status_fn)(uint32_t, uint32_t, uint32_t);

    const uint32_t link_id = (uint32_t)(uintptr_t)arg0;
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)arg1;
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
    uint32_t status = 0x0c;

    if (link_id < config[13]) {
        uint32_t env_addr;
        memcpy(&env_addr, llc_env + 4u * link_id, sizeof env_addr);

        if (env_addr != 0) {
            const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;

            if ((env[68] & 3u) != 3u) {
                if (cmd[2] != 0x3b) {
                    status = 0x12;
                } else if (((get_proc_fn)r_ip_funcs_p[1652 / 4])
                               (link_id, 1) != 0) {
                    ((notify_proc_fn)r_ip_funcs_p[1536 / 4])
                        (link_id, 8, cmd[2]);
                    status = 0;
                }
            }
        }
    }

    ((send_status_fn)r_ip_funcs_p[1584 / 4])(link_id, arg2, status);
    return 0;
}
