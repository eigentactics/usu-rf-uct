/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *appie_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint16_t appie_length(const uint8_t *src)
{
    return (uint16_t)((uint16_t)src[0] | ((uint16_t)src[1] << 8));
}

uint8_t *add_appie(uint8_t *dst, const uint8_t *src)
{
    uint16_t len = appie_length(src);
    appie_memcpy(dst, src + 2, len);

    /* The copy can overwrite the length field, so read it again. */
    return dst + appie_length(src);
}
