/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

void wifi_init_key(uint8_t *key)
{
    /* Keep both external calls, including the overlapping writes. */
    void *(*volatile fill)(void *, int, size_t) = memset;

    fill(key, 0, 168);
    fill(key + 8, 255, 144);
}
