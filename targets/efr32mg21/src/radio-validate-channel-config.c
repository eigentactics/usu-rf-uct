/*
 * Reconstructed EFR32xG21 RAIL radio channel configuration validation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void (*volatile sli_rail_dcde16df7cedd595b97bd2a7aa082524)(void *handle, const void *configuration);
extern void sli_rail_e19e9dbc170fb3b61b61cf232a51ebdc(void);
extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t condition, uint32_t file, uint32_t line);
extern void sli_rail_37dcaf6b67da0fa3f13a9cf3e2b6a0ca(const void *configuration);
extern volatile uint32_t sli_rail_e3f89d265704146d54644229f20f73d0[2];
extern const volatile uint32_t sli_rail_77815a23ee974b1b058991f6802f3a27;

uint32_t sl_rail_core_config_channels_helper(void *handle, const volatile uint32_t *configuration)
{
    void (*notify)(void *, const void *) = sli_rail_dcde16df7cedd595b97bd2a7aa082524;
    if (notify) {
        notify(handle, (const void *)configuration);
    }
    uint32_t header = 0;
    if (configuration) {
        header = configuration[0];
    }
    if (!header || *(const volatile uint32_t *)(uintptr_t)header == UINT32_MAX
        || !configuration[3] || !configuration[2]) {
        sli_rail_e19e9dbc170fb3b61b61cf232a51ebdc();
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 65, 386);
        return 33;
    }

    sli_rail_37dcaf6b67da0fa3f13a9cf3e2b6a0ca((const void *)configuration);
    ((volatile uint8_t *)handle)[316] = 0;
    ((volatile uint32_t *)handle)[55] = (uintptr_t)configuration;
    ((volatile uint32_t *)handle)[56] = 0;
    sli_rail_e3f89d265704146d54644229f20f73d0[0] = 0;
    sli_rail_e3f89d265704146d54644229f20f73d0[1] = 0;
    const uint32_t required = configuration[5];
    if (required) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(required == sli_rail_77815a23ee974b1b058991f6802f3a27,
                                                  66, 420);
    }
    return 0;
}
