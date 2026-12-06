/*
 * Reconstructed EFR32xG21 RAIL radio event mask forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_2a4da4d01b26a7f90998f094ef0d126c(void *handle, uint64_t mask, uint64_t selected);

uint32_t sl_rail_config_events(void *handle, uint64_t mask, uint64_t selected)
{
    return sli_rail_2a4da4d01b26a7f90998f094ef0d126c(handle, mask, selected);
}

extern __typeof__(sl_rail_config_events) RAIL_ConfigEvents __attribute__((alias("sl_rail_config_events")));
