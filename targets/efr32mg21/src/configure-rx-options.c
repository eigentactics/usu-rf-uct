/*
 * Reconstructed EFR32xG21 RAIL RX option dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_c1ee6010aaf86bbd071153c63f21d1bb(void *handle, uint32_t mask, uint32_t options);

uint32_t sl_rail_config_rx_options(void *handle, uint32_t mask, uint32_t options)
{
    return sli_rail_c1ee6010aaf86bbd071153c63f21d1bb(handle, mask, options);
}

extern __typeof__(sl_rail_config_rx_options) RAIL_ConfigRxOptions __attribute__((alias("sl_rail_config_rx_options")));
