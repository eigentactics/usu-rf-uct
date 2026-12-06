/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*dhkey_fn)(uint32_t, uint8_t *, const uint8_t *,
                             const uint8_t *, uint32_t, uint32_t);
typedef void (*command_status_fn)(uint32_t, uint32_t);

uint32_t f_hci_le_generate_dhkey_cmd_handler(uint32_t command_addr,
                                           uint32_t opcode)
{
    uint8_t *env = (uint8_t *)p_llm_env;
    uint32_t status = 12;

    for (unsigned int offset = 195; offset > 164; --offset) {
        if (env[offset] != 0) {
            const uint8_t *command =
                (const uint8_t *)(uintptr_t)command_addr;
            dhkey_fn generate = (dhkey_fn)r_modules_funcs_p[872 / 4];

            status = generate(2, env + 164, command, command + 32, 9, 0);
            break;
        }
    }

    command_status_fn send_status = (command_status_fn)r_ip_funcs_p[1212 / 4];
    send_status(opcode, status);
    return 0;
}
