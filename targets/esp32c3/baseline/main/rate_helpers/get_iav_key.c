/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *(*get_key_cb)(const uint8_t *);

void *get_iav_key(const uint8_t *addr)
{
    if (addr == NULL)
        return NULL;

    void *(*cb)(const uint8_t *) = get_key_cb;
    if (cb == NULL)
        return NULL;

    return cb(addr);
}
