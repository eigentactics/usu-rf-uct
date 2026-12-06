/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 PHY and option initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void sli_rail_af0684dbd07a3baa02769cd79510d694(void);
extern void sli_rail_f0f851116f368bc625e2a9fc0cccaa69(void *handle, const void *phy);
extern void sli_rail_afeea334a0413e3fba4d9024b9c8696e(void *handle, uint16_t options);
extern void sli_rail_fc431c63280fcec9c8f1f2616df249e6(void *handle, uint32_t mask, uint32_t options);

uint32_t sli_rail_66d345e90816f39971179025c7079256(void *handle, const void *phy, uint16_t options)
{
    sli_rail_af0684dbd07a3baa02769cd79510d694();
    sli_rail_f0f851116f368bc625e2a9fc0cccaa69(handle, phy);
    sli_rail_af0684dbd07a3baa02769cd79510d694();
    if (options <= 11) {
        options &= (uint16_t)~8u;
    }
    sli_rail_afeea334a0413e3fba4d9024b9c8696e(handle, options);
    sli_rail_fc431c63280fcec9c8f1f2616df249e6(handle, UINT32_C(1) << 17, 0);
    return 0;
}
