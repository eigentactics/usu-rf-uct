/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*ke_event_callback_t)(void);

extern struct {
    uint32_t event_bits;
    ke_event_callback_t callbacks[15];
} ke_event_env;

extern void r_ble_log_internal_x2(const void *message,
                                 ke_event_callback_t callback,
                                 uint32_t value);

extern void r_assert_param(uint32_t event, ke_event_callback_t callback,
                           const char *file, uint32_t line);

/* "ke_event.c", .LC0 of ke_event.o (+0x46..+0x4e loads it into a2), exported by
 * the archive rewrite. */
extern const char r_ke_event_callback_set_lc0[] __asm__("w59_ke_event_LC0");

uint32_t r_ke_event_callback_set(uint32_t event, ke_event_callback_t callback)
{
    uint32_t status;

    if (event > 14u || callback == 0)
        r_assert_param(event, callback, r_ke_event_callback_set_lc0, 98u);

    if (event <= 14u) {
        ke_event_env.callbacks[event] = callback;
        status = 0u;
    } else {
        status = 3u;
    }

    r_ble_log_internal_x2((const void *)(uintptr_t)0x400a0230u,
                         callback, (status << 8) | event);
    return status;
}
