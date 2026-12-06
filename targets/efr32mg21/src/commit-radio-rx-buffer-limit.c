/*
 * Reconstructed EFR32xG21 RAIL radio RX buffer limit dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(const volatile uint32_t *)(uintptr_t)(address))

struct radio_rx_limit {
    uint8_t reserved[52];
    uint16_t capacity;
    uint8_t reserved_after_capacity[18];
    const void *active_buffer;
};

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t saved);
extern void sli_rail_53ead1b019a1cdfd0829dbc64825eeac(const void *payload, uint32_t limit, uint32_t finalize);

uint32_t sli_rail_2fd87bc1616c65bab5aaf8241d078d01(const volatile struct radio_rx_limit *state,
                                                     const void *payload, uint32_t limit)
{
    if (limit > state->capacity) {
        return 33;
    }
    if (payload == state->active_buffer) {
        payload = 0;
    }
    const uint32_t saved = CORE_EnterCritical();
    const uint32_t mode = (REG32(0xb802000cu) >> 24) & 15;
    if ((4992u & (UINT32_C(1) << mode)) == 0 || (REG32(0xb8020070u) & (UINT32_C(1) << 17)) == 0) {
        sli_rail_53ead1b019a1cdfd0829dbc64825eeac(payload, limit, 1);
    }
    CORE_ExitCritical(saved);
    return 0;
}
