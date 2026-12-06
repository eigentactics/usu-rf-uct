/*
 * Reconstructed EFR32xG21 RAIL antenna configuration forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_d035493dc985426c706a16725f81a4c1(const void *configuration);

uint32_t sl_rail_config_antenna(void *handle, const void *configuration)
{
    (void)handle;
    return sli_rail_d035493dc985426c706a16725f81a4c1(configuration);
}

extern __typeof__(sl_rail_config_antenna) RAIL_ConfigAntenna __attribute__((alias("sl_rail_config_antenna")));
