/*
 * Reconstructed EFR32xG21 RAIL TX FIFO configuration and start offset.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9(void *handle, void *buffer, uint16_t size,
                                                        uint16_t initial);
extern void sli_rail_4334c7de6061e86b05f770aec355bce4(void *handle, uint16_t offset);

uint32_t sl_rail_set_tx_fifo(void *handle, void *buffer, uint16_t size, uint16_t initial, uint16_t offset)
{
    if (offset && !initial) {
        return 33;
    }
    const uint32_t status = sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9(handle, buffer, size,
                                                                   (uint16_t)(initial + offset));
    if (!status && offset) {
        sli_rail_4334c7de6061e86b05f770aec355bce4(handle, offset);
    }
    return status;
}
