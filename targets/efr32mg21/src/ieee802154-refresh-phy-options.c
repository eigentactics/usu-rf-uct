/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 PHY option refresh.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint16_t sli_rail_788b3657c509a8fc304f09cc58d808a3(void *handle);
extern void sli_rail_afeea334a0413e3fba4d9024b9c8696e(void *handle, uint16_t options);

void sli_rail_ed4c2a7747fdb9a9b929d9376369347c(void *handle)
{
    uint16_t options = sli_rail_788b3657c509a8fc304f09cc58d808a3(handle);
    sli_rail_afeea334a0413e3fba4d9024b9c8696e(handle, options);
}
