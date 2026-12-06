/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void lmacDiscardMSDU(void *, void *, uint8_t, uint8_t);

void lmacDiscardAgedMSDU(void *first, void *second, uint8_t flags)
{
    lmacDiscardMSDU(first, second, 4, flags);
}
