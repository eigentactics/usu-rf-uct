/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void *p_llm_env;

typedef uint8_t *(*alloc_event_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_event_fn)(void *);
typedef const uint8_t *(*get_config_fn)(void);

static const uint8_t *load_data_pointer(const uint8_t *p)
{
    uintptr_t address = (uintptr_t)p[0]
                      | ((uintptr_t)p[1] << 8)
                      | ((uintptr_t)p[2] << 16)
                      | ((uintptr_t)p[3] << 24);
    return (const uint8_t *)address;
}

uint32_t f_hci_le_rd_nb_supp_adv_sets_cmd_handler(void *params,
                                                 uint32_t opcode)
{
    (void)params;

    uint8_t *response =
        ((alloc_event_fn)r_modules_funcs_p[50])(0x1101u, 0u, opcode, 2u);
    response[1] = 0;

    uint8_t *env = p_llm_env;
    if (env[215] == 1) {
        response[0] = 12;
    } else {
        env[215] = 2;
        response[0] = 0;

        for (uint8_t i = 0; ; ++i) {
            const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();
            if (i >= config[13])
                break;

            env = p_llm_env;
            const uint8_t *sets = load_data_pointer(env + 8);
            if (sets[68u * i + 64u] <= 3u)
                ++response[1];
        }
    }

    ((send_event_fn)r_ip_funcs_p[35])(response);
    return 0;
}
