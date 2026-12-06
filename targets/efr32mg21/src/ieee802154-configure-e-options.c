/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 checked enhanced option dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(void *handle);
extern uint32_t sli_rail_8fe50548d7c92364e9952b2618407b80(void *handle, uint32_t mask, uint32_t options);

uint32_t sl_rail_ieee802154_config_e_options(void *handle, uint32_t mask, uint32_t options)
{
    if (!sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(handle)) {
        return 2;
    }
    return sli_rail_8fe50548d7c92364e9952b2618407b80(handle, mask, options);
}

extern __typeof__(sl_rail_ieee802154_config_e_options) RAIL_IEEE802154_ConfigEOptions __attribute__((alias("sl_rail_ieee802154_config_e_options")));
