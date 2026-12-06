/*
 * Reconstructed EFR32xG21 RAIL symbol rate request forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_abc7196ead04976a18289a1791500047(void *handle);

uint32_t sl_rail_get_symbol_rate(void *handle)
{
    return sli_rail_abc7196ead04976a18289a1791500047(handle);
}

extern __typeof__(sl_rail_get_symbol_rate) RAIL_GetSymbolRate __attribute__((alias("sl_rail_get_symbol_rate")));
