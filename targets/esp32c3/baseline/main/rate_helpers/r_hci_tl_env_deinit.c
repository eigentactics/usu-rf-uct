/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

typedef const uint8_t *(*plf_get_config_fn)(void);
typedef uint32_t (*osi_release_fn)(void *);
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_hci_tl_env_deinit(void)
{
    plf_get_config_fn get_config = (plf_get_config_fn)r_plf_funcs_p[14];
    const uint8_t *config = get_config();
    uint32_t result = (uint32_t)(uintptr_t)config;
    volatile alias_u32 *slot =
        (volatile alias_u32 *)(void *)(hci_tl_env + 40);

    if (config[23] == 1) {
        void **osi = r_osi_funcs_p;
        void *arg = (void *)(uintptr_t)*slot;
        result = ((osi_release_fn)osi[31])(arg);
    }

    *slot = 0;
    return result;
}
