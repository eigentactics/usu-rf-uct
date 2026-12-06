/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ppTxPkt(uint32_t, uint32_t);

int ic_tx_pkt(void *pkt)
{
    return (int)ppTxPkt((uint32_t)(uintptr_t)pkt, 1u);
}
