/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_csa[];

typedef uint32_t csa_word_t __attribute__((__may_alias__));

uint32_t llm_csa_set(uint32_t value)
{
    if (value > 2u)
        return 18u;

    *(csa_word_t *)llm_csa = value;
    return 0u;
}
