/*
 * Reconstructed EFR32xG21 RAIL radio timing profile copy.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#include <stddef.h>

struct timing_profile {
    uint32_t version;
    uint32_t reserved[3];
    const volatile uint32_t *parameters;
};

extern volatile uint32_t sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[4];
extern void *clear_profile(void *destination, int byte, size_t size) __asm__("memset");

void sli_rail_f39a1761ed365f497139ce798b981b67(const struct timing_profile *profile)
{
    if (!profile || profile->version <= 1 || !profile->parameters) {
        clear_profile((void *)sli_rail_f9bca167b18e7011edfdb6d3ce9531c6, 0, 16);
        return;
    }

    const volatile uint32_t *parameters = profile->parameters;
    volatile uint32_t *saved = sli_rail_f9bca167b18e7011edfdb6d3ce9531c6;
    saved[0] = parameters[0];
    saved[1] = parameters[1];
    uint32_t base = parameters[2];
    uint32_t extended = profile->version > 16 ? parameters[3] : base;
    saved[2] = base;
    saved[3] = extended;
}
