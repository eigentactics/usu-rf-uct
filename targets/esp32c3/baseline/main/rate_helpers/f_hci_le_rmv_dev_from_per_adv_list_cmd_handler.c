/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t f_hci_le_rmv_dev_from_per_adv_list_cmd_handler(uint32_t command,
                                                       uint32_t opcode)
{
    const uint8_t *params = (const uint8_t *)(uintptr_t)command;
    uint32_t status = 0x12;

    if (params[7] <= 15u && params[0] <= 1u) {
        uint8_t *env = p_llm_env;
        void **ip = r_ip_funcs_p;

        status = 0x0c;
        if (env[215] != 1u) {
            env[215] = 2u;
            uint32_t count = ((uint32_t (*)(void))ip[1296 / 4])();
            const uint8_t *config =
                ((const uint8_t *(*)(void))r_plf_funcs_p[56 / 4])();

            if (count >= config[13]) {
                const uint8_t *address = params + 1;
                uint32_t index =
                    ((uint32_t (*)(const uint8_t *, uint32_t))
                         r_ip_funcs_p[1224 / 4])(address, params[0]);

                status = 0x42;
                if (index <= 11u) {
                    uint32_t offset = 10u * index;
                    uint8_t *entry = (uint8_t *)p_llm_env + offset;

                    if ((entry[45] & 4u) != 0u) {
                        uint32_t mask = UINT32_C(1) << (params[7] & 31u);
                        void **remove_table = r_ip_funcs_p;
                        uint16_t *sid_bits = (uint16_t *)(void *)(entry + 42);

                        *sid_bits = (uint16_t)(*sid_bits & ~mask);
                        ((void (*)(uint32_t, const uint8_t *, uint32_t, uint32_t))
                             remove_table[604 / 4])(index, address, params[0],
                                                    (uint16_t)mask);

                        entry = (uint8_t *)p_llm_env + offset;
                        status = 0;
                        if (*(const uint16_t *)(const void *)(entry + 42) == 0u) {
                            uint8_t flags = entry[45];
                            entry[45] = (uint8_t)(flags & ~((flags & 2u) ? 4u : 5u));
                        }
                    }
                }
            }
        }
    }

    ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
