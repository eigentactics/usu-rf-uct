/*
 * Reconstructed EFR32xG21 RAIL PTI protocol request forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_4775d80a8fe4d9976ce86a6ec19b0158(void *handle, uint8_t protocol);

uint32_t sl_rail_set_pti_protocol(void *handle, uint8_t protocol)
{
    return sli_rail_4775d80a8fe4d9976ce86a6ec19b0158(handle, protocol);
}

extern __typeof__(sl_rail_set_pti_protocol) RAIL_SetPtiProtocol __attribute__((alias("sl_rail_set_pti_protocol")));
