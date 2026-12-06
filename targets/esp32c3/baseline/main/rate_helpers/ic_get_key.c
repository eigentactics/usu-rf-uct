/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern int hal_crypto_get_key_entry(uint32_t, uint32_t, uint32_t, void *);

int ic_get_key(uint8_t *out0, uint32_t *out1, uint32_t *out2,
               uint8_t *out_bytes, uint32_t arg4, uint32_t arg5,
               uint32_t arg6)
{
    _Alignas(uint32_t) uint8_t entry[9] = {0};

    (void)hal_crypto_get_key_entry(arg4, arg5, arg6, entry);
    *out0 = entry[0];
    *out1 = entry[1];
    *out2 = entry[2];

    /* Keep the external memcpy call rather than inlining the copy. */
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    (void)copy_bytes(out_bytes, entry + 3, 6);

    return 0;
}
