/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t hci_tl_env[];

typedef const uint8_t *(*platform_get_config_fn)(void);
typedef void *(*osi_alloc_fn)(uint32_t);
typedef uint32_t __attribute__((__may_alias__)) env_word_t;

uint32_t r_hci_tl_env_init(void)
{
    platform_get_config_fn get_config =
        (platform_get_config_fn)r_plf_funcs_p[14];
    const uint8_t *config = get_config();

    if (config[23] != 1)
        return 1;

    osi_alloc_fn alloc = (osi_alloc_fn)r_osi_funcs_p[30];
    uint32_t addr = (uint32_t)(uintptr_t)alloc(260);

    *(volatile env_word_t *)(void *)(hci_tl_env + 0x28) = addr;
    return addr != 0;
}
