/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*send_completion_fn)(uint32_t, uint32_t);
typedef void (*release_adv_set_fn)(uint32_t);

static uint8_t adv_set_count(void)
{
    return ((get_config_fn)r_plf_funcs_p[56 / 4])()[13];
}

static uint8_t adv_set_state(uint8_t index)
{
    const uint8_t *slot = (const uint8_t *)p_llm_env + 8;
    uint32_t address = (uint32_t)slot[0]
                     | ((uint32_t)slot[1] << 8)
                     | ((uint32_t)slot[2] << 16)
                     | ((uint32_t)slot[3] << 24);
    const uint8_t *sets = (const uint8_t *)(uintptr_t)address;

    return sets[68u * index + 64u];
}

uint32_t f_hci_le_clear_adv_sets_cmd_handler(uint32_t unused, uint32_t opcode)
{
    uint8_t *env = (uint8_t *)p_llm_env;
    uint32_t status = 12;
    uint8_t index;

    (void)unused;

    if (env[215] != 1) {
        env[215] = 2;

        for (index = 0; index < adv_set_count(); ++index) {
            uint8_t state = adv_set_state(index);

            if ((uint8_t)(state - 2) <= 1 ||
                (uint8_t)(state - 12) <= 1)
                break;
        }

        /* The original queries the limit again after the scan. */
        if (index >= adv_set_count()) {
            for (index = 0; index < adv_set_count(); ++index) {
                if (adv_set_state(index) == 1)
                    ((release_adv_set_fn)r_ip_funcs_p[1360 / 4])(index);
            }
            status = 0;
        }
    }

    ((send_completion_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
