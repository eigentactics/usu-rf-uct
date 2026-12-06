/*
 * Reconstructed EFR32xG21 RAIL buffer controller RX packet latch clearing.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern uint32_t sli_rail_f921a6fdde390c986016ab0c8bf49fae(uint8_t *handle, uintptr_t packet);

void sli_rail_31258cb71f8a6b9069347d576bc679f0(void)
{
    uintptr_t packet = sli_rail_101f4b3f7ec22758e9c3af4867b037bf;
    if (packet) {
        if (!(packet & 1u)) {
            sli_rail_f921a6fdde390c986016ab0c8bf49fae(RAIL_ActiveHandle, packet);
        }
        sli_rail_101f4b3f7ec22758e9c3af4867b037bf = 0;
    }
}
