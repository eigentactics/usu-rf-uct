/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t txframe_word_t __attribute__((__may_alias__));

uint32_t settxframe_rate(void *first, void *second, uint32_t offset,
                         uint32_t rate)
{
    volatile txframe_word_t *word = first;
    uint32_t adjusted = offset + UINT32_C(40);

    if (rate > UINT32_C(16)) {
        uint32_t old = *word;
        *word = (old & UINT32_C(0xf9ffffff)) | UINT32_C(0x02000000);
        *(volatile txframe_word_t *)second =
            (adjusted << 8) | (rate & UINT32_C(7));
    } else {
        *word = (rate << 12) | adjusted;
    }

    return (uint32_t)(uintptr_t)first;
}
