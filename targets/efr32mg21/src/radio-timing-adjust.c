/*
 * Reconstructed EFR32xG21 RAIL signed radio timing adjustment.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_34bce41ab8660dd545debb2103a67a60(uint32_t ticks);
extern const volatile int32_t *sli_rail_cb8a12f5bd0c458ceee6331009f9048b(const void *profile);

uint32_t sli_rail_80090d97c419b275ef1f41db6daa21d4(const void *handle, uint32_t ticks, uint32_t reserved,
                                                   uint32_t base)
{
    (void)reserved;
    uint32_t converted = sli_rail_34bce41ab8660dd545debb2103a67a60(ticks);
    const void *profile = ((const void *const *)handle)[57];
    int32_t delta = sli_rail_cb8a12f5bd0c458ceee6331009f9048b(profile)[1];
    uint32_t rounded = (uint32_t)delta + (delta < 0 ? -500u : 500u);
    return base + converted + (uint32_t)((int32_t)rounded / -1000);
}
