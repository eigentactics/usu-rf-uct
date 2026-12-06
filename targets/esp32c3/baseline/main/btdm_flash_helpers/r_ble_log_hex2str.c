/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

/*
 * Retail ble_log.o storage, exported by the archive rewrite: the 129-byte
 * output buffer str.0 and the 17-byte table hex.1 ("0123456789abcdef").
 * Retail writes up to 2 * 129 + 1 bytes into str.0, past its end; using the
 * same storage keeps that behaviour identical.
 */
extern char ble_log_hex_str[] __asm__("w59_ble_log_str_0");
extern const char ble_log_hex_digits[] __asm__("w59_ble_log_hex_1");

#define HEX2STR_MAX_INPUT 129u

char *r_ble_log_hex2str(const void *data, size_t len)
{
    if (data == NULL || len == 0)
        return NULL;
    if (len > HEX2STR_MAX_INPUT)
        len = HEX2STR_MAX_INPUT;

    const volatile unsigned char *src = data;
    volatile char *dst = ble_log_hex_str;
    for (size_t i = 0; i < len; ++i) {
        /* Keep both reads: the first store may overlap src[i]. */
        dst[2 * i] = ble_log_hex_digits[src[i] >> 4];
        dst[2 * i + 1] = ble_log_hex_digits[src[i] & 0x0f];
    }
    dst[2 * len] = '\0';
    return ble_log_hex_str;
}
