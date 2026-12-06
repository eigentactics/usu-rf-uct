/*
 * Reconstructed EFR32xG21 RAIL multitimer cancellation dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t (*cancel_timer_t)(void *);
extern const unsigned char *sli_rail_813dcaad6866f2821b51b623b01c96aa(void);

uint32_t sl_rail_cancel_multi_timer(void *handle, void *timer)
{
    (void)handle;
    const unsigned char *operations = sli_rail_813dcaad6866f2821b51b623b01c96aa();
    cancel_timer_t cancel;
    __builtin_memcpy(&cancel, operations + 24, sizeof(cancel));
    return cancel(timer);
}
