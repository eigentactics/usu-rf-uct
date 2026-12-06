/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*adv_lookup_fn)(uint8_t, void *);
typedef const uint8_t *(*config_get_fn)(void);
typedef void (*adv_release_fn)(uint32_t);
typedef void (*cmd_complete_fn)(uint32_t, uint8_t);

static const uint8_t *adv_record(uint32_t id)
{
    const uint8_t *env = p_llm_env;
    uint32_t base = (uint32_t)env[8]
                  | ((uint32_t)env[9] << 8)
                  | ((uint32_t)env[10] << 16)
                  | ((uint32_t)env[11] << 24);
    return (const uint8_t *)(uintptr_t)(base + 68u * id);
}

uint32_t f_hci_le_rmv_adv_set_cmd_handler(void *params, uint32_t opcode)
{
    uint8_t *env = p_llm_env;
    uint8_t status = 0x0c;

    if (env[215] != 1) {
        uint32_t lookup_scratch;
        env[215] = 2;
        uint32_t id = ((adv_lookup_fn)r_ip_funcs_p[1348 / 4])(
            *(const uint8_t *)params, &lookup_scratch);

        if (id == 0xff) {
            status = 0x42;
        } else {
            const uint8_t *record = adv_record(id);
            if (record[64] == 1) {
                uint8_t linked_id = record[61];
                const uint8_t *config =
                    ((config_get_fn)r_plf_funcs_p[56 / 4])();

                if (linked_id >= config[13] ||
                    adv_record(linked_id)[64] == 10) {
                    ((adv_release_fn)r_ip_funcs_p[1360 / 4])(id);
                    status = 0;
                }
            }
        }
    }

    ((cmd_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
