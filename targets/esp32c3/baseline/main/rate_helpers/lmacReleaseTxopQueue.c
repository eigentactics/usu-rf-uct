/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/lmac.h"

extern uint8_t g_txop_queue_status[3];

void lmacReleaseTxopQueue(uint8_t ac)
{
    uint8_t *queue_index = our_instances_ptr +
                           (size_t)ac * sizeof(struct lmac_ac) +
                           offsetof(struct lmac_ac, txop_queue);
    g_txop_queue_status[*queue_index] = 1u;
    *queue_index = LMAC_TXOP_QUEUE_NONE;
}
