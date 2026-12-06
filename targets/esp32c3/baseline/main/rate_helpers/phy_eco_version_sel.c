/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns with a0 unchanged. */
uint32_t phy_eco_version_sel(uint32_t incoming_a0)
{
    return incoming_a0;
}
