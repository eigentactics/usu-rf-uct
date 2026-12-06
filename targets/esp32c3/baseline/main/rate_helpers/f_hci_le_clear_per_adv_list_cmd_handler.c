/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t f_hci_le_clear_per_adv_list_cmd_handler(uint32_t unused,
                                                uint32_t opcode)
{
    typedef uint32_t (*count_fn)(void);
    typedef const uint8_t *(*config_fn)(void);
    typedef void (*update_fn)(uint32_t, uint8_t *, uint32_t, uint32_t);
    typedef void (*complete_fn)(uint32_t, uint32_t);

    uint8_t *env = p_llm_env;
    uint32_t status = 12;

    (void)unused;

    if (env[215] != 1) {
        env[215] = 2;

        uint32_t count = ((count_fn)r_ip_funcs_p[1296 / 4])();
        const uint8_t *config = ((config_fn)r_plf_funcs_p[56 / 4])();

        if (count >= config[13]) {
            for (uint32_t i = 0; i < 12; ++i) {
                uint8_t *entry = (uint8_t *)p_llm_env + 36 + 10 * i;
                uint8_t flags = entry[9];

                if ((flags & 1u) == 0)
                    continue;

                entry[9] = (uint8_t)(flags & ((flags & 2u) ? 0xfbu : 0xfau));
                update_fn update = (update_fn)r_ip_funcs_p[604 / 4];
                uint32_t addr_type = entry[8];
                *(uint16_t *)(entry + 6) = 0;
                update(i, entry, addr_type, UINT16_MAX);
            }

            status = 0;
        }
    }

    ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
