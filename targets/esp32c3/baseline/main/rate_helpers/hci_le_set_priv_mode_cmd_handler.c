/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

/* These signatures describe the register arguments and results on RV32 ILP32. */
typedef uint32_t (*busy_check_fn)(uint32_t, uint32_t);
typedef uint32_t (*privacy_update_fn)(const uint8_t *, uint32_t, uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t);

uint32_t hci_le_set_priv_mode_cmd_handler(uint32_t param, uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    const uint8_t *env = (const uint8_t *)p_llm_env;
    uint8_t resolution_enabled = env[198];
    void **table = r_ip_funcs_p;
    uint32_t status = 12;

    if (resolution_enabled == 0 ||
        ((busy_check_fn)table[1284 / 4])(param, opcode) == 0) {
        uint32_t mode = cmd[7];
        status = 18;

        if (mode <= 1) {
            uint32_t addr_type = cmd[0];

            if (addr_type <= 1) {
                table = r_ip_funcs_p;
                status = ((privacy_update_fn)table[652 / 4])(
                    cmd + 1, addr_type, mode);
            }
        }
    }

    table = r_ip_funcs_p;
    ((command_complete_fn)table[1208 / 4])(opcode, status);
    return 0;
}
