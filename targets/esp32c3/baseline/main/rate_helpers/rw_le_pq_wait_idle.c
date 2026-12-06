/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_pq_wait_idle(uint32_t addr)
{
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)0x60031014u;
    volatile uint32_t *const ack =
        (volatile uint32_t *)(uintptr_t)0x60031018u;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)addr;
    volatile uint32_t *const word_300 =
        (volatile uint32_t *)(uintptr_t)0x3fcd0300u;
    volatile uint32_t *const word_320 =
        (volatile uint32_t *)(uintptr_t)0x3fcd0320u;

    while ((*status & 0x20u) == 0u) {
    }

    *ack |= 0x20u;
    *control &= 0xffffffc7u;
    *word_300 &= 0xffff7fffu;
    *word_320 &= 0xffff7fffu;

    return addr;
}
