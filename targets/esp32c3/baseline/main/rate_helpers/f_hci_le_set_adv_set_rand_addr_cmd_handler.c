/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*adv_handle_to_id_fn)(uint32_t, uint32_t);
typedef const uint8_t *(*get_platform_config_fn)(uint32_t);
typedef void (*set_adv_random_address_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t);

static uint8_t *load_pointer(const uint8_t *address)
{
    uint8_t *value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

uint32_t f_hci_le_set_adv_set_rand_addr_cmd_handler(void *command,
                                                  uint32_t opcode)
{
    const uint8_t *cmd = command;
    uint8_t *env = p_llm_env;
    uint32_t status = 0x0c;

    if (env[215] != 1) {
        void **ip = r_ip_funcs_p;
        env[215] = 2;

        uint32_t id = ((adv_handle_to_id_fn)ip[1348 / 4])(cmd[0], 0);

        /* The lookup result is still in a0 when this callback is invoked. */
        const uint8_t *config =
            ((get_platform_config_fn)r_plf_funcs_p[56 / 4])(id);

        status = 0x42;
        if (id < config[13]) {
            env = p_llm_env;
            uint8_t *set = load_pointer(env + 8) + 68u * id;
            uint8_t state = set[64];
            const uint8_t *params = load_pointer(set);

            if (state == 2 && (params[2] & 1u) != 0) {
                status = 0x0c;
            } else {
                memcpy(set + 4, cmd + 1, 6);
                status = 0;

                if (state == 2) {
                    uint32_t low = (uint32_t)cmd[1]
                                 | ((uint32_t)cmd[2] << 8)
                                 | ((uint32_t)cmd[3] << 16)
                                 | ((uint32_t)cmd[4] << 24);
                    uint32_t high = (uint32_t)cmd[5]
                                  | ((uint32_t)cmd[6] << 8);
                    ((set_adv_random_address_fn)r_ip_funcs_p[464 / 4])(
                        id, low, high);
                }
            }
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
