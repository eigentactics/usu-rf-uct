/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t sc_aes_key[32];

uint32_t sc_get_key(uint32_t dst, uint32_t len)
{
    memcpy((void *)(uintptr_t)dst, sc_aes_key, (size_t)len);
    return 0;
}
