/*
 * Reconstructed EFR32xG21 RAIL radio HAL TX FIFO update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct radio_tx_fifo {
    uint8_t reserved[20];
    uint16_t capacity;
};

extern void sli_rail_cd2294a9b77625e0ea5276bdf2a90514(void);
extern uint32_t sli_rail_298551e25bc9b0b2620f0afa1f8b1336(const volatile struct radio_tx_fifo *state);
extern void sli_rail_d098fb7ee08dc8d454a1df118de69bc4(uintptr_t port, const void *source, uint32_t length);

uint32_t sli_rail_df21cd846fe2c2c767ed33585799c7e8(const volatile struct radio_tx_fifo *state,
                                                     const void *source, uint32_t length, uint32_t reset)
{
    uint32_t available;
    if (reset) {
        sli_rail_cd2294a9b77625e0ea5276bdf2a90514();
        available = state->capacity;
    } else {
        available = sli_rail_298551e25bc9b0b2620f0afa1f8b1336(state);
    }
    const uint16_t count = (uint16_t)(length < available ? length : available);
    sli_rail_d098fb7ee08dc8d454a1df118de69bc4(0x54004008u, source, count);
    return count;
}
