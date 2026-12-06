/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_csa[];

uint32_t llm_csa_get(void)
{
    return llm_csa[0];
}
