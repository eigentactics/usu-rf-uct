/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint64_t s_tbttstart;

uint64_t hal_tsf_get_tbttstart(void)
{
    return s_tbttstart;
}
