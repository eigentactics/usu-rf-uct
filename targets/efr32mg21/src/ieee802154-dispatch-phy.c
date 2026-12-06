/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 PHY initializer dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t (*configure_phy_t)(void *);

uint32_t sli_rail_32889d97e4b61459c43022425a5ba12c(void *handle, configure_phy_t initialize)
{
    return initialize(handle);
}
