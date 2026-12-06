/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void *p_le_scan_duplicate_option;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;
extern uint32_t llm_hci_env_deinit(void);

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*config_callback_fn)(const uint8_t *);
typedef void (*release_fn)(void *);

uint32_t r_llm_env_deinit(void)
{
    if (p_llm_env != NULL) {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])();
        if (config[35] != 0)
            ((config_callback_fn)r_ip_funcs_p[335])(config);

        void *allocation;
        memcpy(&allocation, (const uint8_t *)p_llm_env + 8,
               sizeof allocation);
        if (allocation != NULL) {
            ((release_fn)r_osi_funcs_p[31])(allocation);
            void *empty = NULL;
            memcpy((uint8_t *)p_llm_env + 8, &empty, sizeof empty);
        }

        ((release_fn)r_osi_funcs_p[31])(p_llm_env);
        p_llm_env = NULL;
    }

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])();
    if (config[35] != 0) {
        void *option = p_le_scan_duplicate_option;
        if (option != NULL) {
            ((release_fn)r_osi_funcs_p[31])(option);
            p_le_scan_duplicate_option = NULL;
        }
    }

    return llm_hci_env_deinit();
}
