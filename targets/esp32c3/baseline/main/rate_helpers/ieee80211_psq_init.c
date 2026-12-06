/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"

extern void *psq_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t psq_word_t __attribute__((__may_alias__));

void ieee80211_psq_init(struct net80211_psq *psq)
{
    psq_memset(psq, 0, sizeof *psq);
    *(psq_word_t *)((uint8_t *)psq +
                    offsetof(struct net80211_psq, max_depth)) = 10;
}
