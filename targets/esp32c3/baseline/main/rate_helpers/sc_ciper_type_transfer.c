/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *SC_TAG;

typedef void (*sc_log_write_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sc_log_timestamp_fn)(void);

uint32_t sc_ciper_type_transfer(uint32_t type)
{
    static const uint8_t cipher_types[] = {0, 1, 1, 2, 3, 4};

    if (type < sizeof cipher_types)
        return cipher_types[type];

    void **osi = g_osi_funcs_p;
    if (osi != 0) {
        sc_log_write_fn log_write = (sc_log_write_fn)osi[83];

        if (log_write != 0) {
            const char *saved_tag = SC_TAG;
            sc_log_timestamp_fn log_timestamp = (sc_log_timestamp_fn)osi[85];
            uint32_t timestamp = log_timestamp();

            log_write(2, saved_tag, "W (%d) %s: unknow security mode!\n\n",
                      (int)timestamp, (const char *)SC_TAG);
        }
    }

    return 255;
}
