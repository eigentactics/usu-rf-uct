/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void pp_post(uint32_t, uint32_t);

void lmacProcessAllTxTimeout(void)
{
    pp_post(22u, 0u);
}
