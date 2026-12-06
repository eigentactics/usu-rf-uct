/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

int wifi_pmk_is_valid(const uint8_t *pmk)
{
    uint8_t invalid_pmk[32];
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    int (*volatile call_memcmp)(const void *, const void *, size_t) = memcmp;

    call_memset(invalid_pmk, 0xff, sizeof invalid_pmk);
    return call_memcmp(invalid_pmk, pmk, sizeof invalid_pmk) != 0;
}
