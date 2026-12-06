/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern const volatile uint8_t sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");

typedef uint32_t (*cca_get_config_fn)(void);
typedef void (*cca_ip_init_fn)(uint32_t);
typedef void (*cca_platform_init_fn)(uint32_t, uint32_t, uint32_t);

static void cca_update_register(uint32_t config)
{
    const volatile uint8_t *bytes =
        (const volatile uint8_t *)(uintptr_t)config;

    if (bytes[25] == 1u) {
        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x600110d4);
        uint32_t value = *reg;
        *reg = (value & UINT32_C(0xfe1fffff)) | UINT32_C(0x00200000);
    }
}

uint32_t r_cca_init(uint32_t mode)
{
    if (mode == 0u) {
        uint32_t config = ((cca_get_config_fn)r_plf_funcs_p[60])();
        const volatile uint8_t *bytes =
            (const volatile uint8_t *)(uintptr_t)config;

        if (bytes[25] == 1u) {
            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x600110d4);
            uint32_t value = *reg;
            *reg = (value & UINT32_C(0xfe1fffff)) | UINT32_C(0x00200000);
            ((cca_ip_init_fn)r_ip_funcs_p[71])(1u);
        }

        if (sdk_cfg_priv_opts_bytes[12] != 0u)
            ((cca_platform_init_fn)r_plf_funcs_p[57])(0u, 0u, 0u);
    } else {
        uint32_t adjusted = (uint8_t)(mode - 1u);
        if (adjusted > 1u)
            return adjusted;
    }

    uint32_t config = ((cca_get_config_fn)r_plf_funcs_p[60])();
    cca_update_register(config);
    return config;
}
