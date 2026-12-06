/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];

uint32_t lld_dtm_is_ongoing(void)
{
    uint32_t word;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r" (word)
                      : "r" (lld_test_env)
                      : "memory");
    return word != 0;
}
