/*
 * Reconstructed EFR32xG21 RAIL channel configuration callback selection.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef void (*channel_callback)(void);

extern channel_callback volatile sli_rail_0b4d4912d0d1e6774d63e0d6b6db0eb4;
extern void sli_rail_db926409e556c7e73d15fec818f5b1d6(void);
extern void sli_rail_ee8e30d6c3ef95b8e8dca03da7401c07(void *handle);

void sli_rail_ae1c971823300cdc95a697ee27859a7c(void *handle)
{
    channel_callback callback = sli_rail_db926409e556c7e73d15fec818f5b1d6;
    if (handle) {
        sli_rail_ee8e30d6c3ef95b8e8dca03da7401c07(handle);
        const uintptr_t address = ((const volatile uint32_t *)handle)[58];
        if (address) {
            callback = (channel_callback)address;
        }
    }
    sli_rail_0b4d4912d0d1e6774d63e0d6b6db0eb4 = callback;
}
