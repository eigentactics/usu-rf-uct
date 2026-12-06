/*
 * Reconstructed EFR32xG21 RAIL antenna mode selection and default profile dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

struct antenna_profile {
    uint32_t words[4];
};

extern volatile uint8_t sli_rail_7349df7e1a216460766beef62f1393b6;
extern const struct antenna_profile rail_default_antenna_profile;
extern void *volatile RAIL_ActiveHandle;
extern void sli_rail_180789e54523ec093dde33f764dd8f42(void *handle,
                                                    const struct antenna_profile *profile, uint32_t mode);

void sli_rail_7c4474e9c252fd93501bbf7d6298f3d3(uint32_t mode, uint32_t skip_default)
{
    sli_rail_7349df7e1a216460766beef62f1393b6 = (uint8_t)mode;
    const uintptr_t enable = mode ? 0xb80223fcu : 0xb80213fcu;
    REG32(enable) = UINT32_C(1) << 3;
    if (skip_default == 0) {
        const struct antenna_profile profile = rail_default_antenna_profile;
        sli_rail_180789e54523ec093dde33f764dd8f42(RAIL_ActiveHandle, &profile, mode);
    }
}
