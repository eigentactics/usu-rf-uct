/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t sc_aes_key[32];

/* Preserve the external call rather than allowing builtin expansion. */
extern void *sc_external_memset(void *, int, size_t) __asm__("memset");

uint32_t sc_aes_crypt_init(void)
{
    sc_external_memset(sc_aes_key, 0, sizeof sc_aes_key);
    return 0;
}
