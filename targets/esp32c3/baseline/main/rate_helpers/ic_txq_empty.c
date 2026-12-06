/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ppTxqEmpty(void);

uint32_t ic_txq_empty(void)
{
    return ppTxqEmpty();
}
