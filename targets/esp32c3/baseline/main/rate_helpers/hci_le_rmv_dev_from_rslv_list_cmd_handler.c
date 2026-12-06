/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern uint32_t lld_ral_valid_count(void);

typedef uint32_t (*activity_check_fn)(void);
typedef uint32_t (*remove_device_fn)(const uint8_t *, uint32_t);
typedef void (*module_update_fn)(uint32_t, uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t);

uint32_t hci_le_rmv_dev_from_rslv_list_cmd_handler(uint32_t param,
                                                uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    uint32_t status = 0x12;

    if (cmd[0] <= 1) {
        const uint8_t *env = (const uint8_t *)p_llm_env;

        status = 0x0c;
        if (env[198] == 0 ||
            ((activity_check_fn)r_ip_funcs_p[1284 / 4])() == 0) {
            status = ((remove_device_fn)r_ip_funcs_p[656 / 4])(
                cmd + 1, cmd[0]);

            if (status == 0 && lld_ral_valid_count() == 0)
                ((module_update_fn)r_modules_funcs_p[184 / 4])(6, 0);
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
