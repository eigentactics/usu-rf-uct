/*
 * Reconstructed EFR32xG21 RAIL optional radio timing profile.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct timing_profile {
    uint32_t version;
    uint32_t reserved[3];
    const uint32_t *parameters;
};

extern const uint32_t sli_rail_12bc68fe404c9669cca1a5e2181bab07[];

const uint32_t *sli_rail_cb8a12f5bd0c458ceee6331009f9048b(const struct timing_profile *profile)
{
    if (profile && profile->version > 1 && profile->parameters) {
        return profile->parameters;
    }
    return sli_rail_12bc68fe404c9669cca1a5e2181bab07;
}
