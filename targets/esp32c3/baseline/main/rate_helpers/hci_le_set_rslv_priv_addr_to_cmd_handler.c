/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*timer_active_fn)(uint32_t, uint32_t);
typedef void (*timer_clear_fn)(uint32_t, uint32_t);
typedef void (*timer_set_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t);

uint32_t hci_le_set_rslv_priv_addr_to_cmd_handler(uint32_t command,
                                                uint32_t opcode)
{
    uint16_t timeout = *(const uint16_t *)(uintptr_t)command;
    uint32_t status = 0x12u;

    if ((uint16_t)(timeout - 1u) <= 0xa1b7u) {
        *(uint16_t *)((unsigned char *)p_llm_env + 196) = timeout;
        status = 0;

        if (((timer_active_fn)r_modules_funcs_p[176 / 4])(6u, 0u) != 0u) {
            ((timer_clear_fn)r_modules_funcs_p[184 / 4])(6u, 0u);

            uint16_t current_timeout =
                *(const uint16_t *)((const unsigned char *)p_llm_env + 196);
            ((timer_set_fn)r_modules_funcs_p[196 / 4])(
                6u, 0u, (uint32_t)current_timeout * 100u);
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
