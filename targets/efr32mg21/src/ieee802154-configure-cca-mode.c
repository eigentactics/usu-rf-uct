/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 CCA mode dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_3d326b0d236bdae0d2e11622754ad724(void *handle, uint32_t mode);

uint32_t sl_rail_ieee802154_config_cca_mode(void *handle, uint32_t mode)
{
    return sli_rail_3d326b0d236bdae0d2e11622754ad724(handle, mode);
}

extern __typeof__(sl_rail_ieee802154_config_cca_mode) RAIL_IEEE802154_ConfigCcaMode __attribute__((alias("sl_rail_ieee802154_config_cca_mode")));
