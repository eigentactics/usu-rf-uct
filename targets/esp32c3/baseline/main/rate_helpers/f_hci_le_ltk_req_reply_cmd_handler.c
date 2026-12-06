/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *(*platform_config_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*procedure_id_fn)(uint32_t, uint32_t);
typedef uint8_t *(*procedure_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*procedure_state_fn)(uint8_t *);
typedef void (*procedure_continue_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t f_hci_le_ltk_req_reply_cmd_handler(void *link_arg,
                                          uint32_t command_arg,
                                          uint32_t opcode)
{
    uint32_t link_id = (uint32_t)(uintptr_t)link_arg;
    uint32_t status = 12;
    const uint8_t *config =
        ((platform_config_fn)r_plf_funcs_p[56 / 4])(link_arg, command_arg,
                                                   opcode);

    if (link_id < config[13]) {
        const uint8_t *env = (const uint8_t *)(uintptr_t)
            load_le32(llc_env + 4u * link_id);

        if (env != NULL && (env[68] & 3u) != 3u &&
            ((procedure_id_fn)r_ip_funcs_p[1656 / 4])(link_id, 1u) == 3u) {
            uint8_t *procedure =
                ((procedure_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 1u);

            if (((procedure_state_fn)r_ip_funcs_p[1664 / 4])(procedure) ==
                14u) {
                void *(*volatile copy)(void *, const void *, size_t) = memcpy;

                copy(procedure + 16,
                     (const void *)(uintptr_t)(command_arg + 2u), 16u);
                ((procedure_continue_fn)r_ip_funcs_p[1436 / 4])(link_id,
                                                                14u, 0u);
                status = 0;
            }
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1584 / 4])(link_id, opcode, status);
    return 0;
}
