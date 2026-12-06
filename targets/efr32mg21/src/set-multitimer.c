/*
 * Reconstructed EFR32xG21 RAIL multitimer dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t (*set_timer_t)(void *, uint32_t, uint8_t, void *, void *);
extern const unsigned char *sli_rail_813dcaad6866f2821b51b623b01c96aa(void);

uint32_t sl_rail_set_multi_timer(void *handle, void *timer, uint32_t expiration, uint8_t mode,
                                void *callback, void *context)
{
    (void)handle;
    const unsigned char *operations = sli_rail_813dcaad6866f2821b51b623b01c96aa();
    set_timer_t set;
    __builtin_memcpy(&set, operations + 20, sizeof(set));
    return set(timer, expiration, mode, callback, context);
}
