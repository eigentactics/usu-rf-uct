/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t sc_aes_key[32];
extern void **g_osi_funcs_p;
extern void *SC_TAG;

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(int, const char *, const char *, ...);

uint32_t sc_set_key(uint32_t key_addr, uint32_t key_len)
{
    if (key_addr != 0 && key_len == 16) {
        /* Keep the external call even when memcpy could be inlined. */
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(sc_aes_key, (const void *)(uintptr_t)key_addr, 16);
        return 0;
    }

    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        log_write_fn log_write = (log_write_fn)osi[332 / 4];
        if (log_write != NULL) {
            const char *tag_before = SC_TAG;
            log_timestamp_fn timestamp = (log_timestamp_fn)osi[340 / 4];
            uint32_t now = timestamp();
            const char *tag_after = SC_TAG;

            log_write(1, tag_before,
                      "E (%d) %s: Setting aes key error, key_len: %d\n",
                      (int)now, tag_after, (int)key_len);
        }
    }

    return UINT32_MAX;
}
