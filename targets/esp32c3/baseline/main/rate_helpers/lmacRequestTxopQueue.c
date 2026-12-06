/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern uint8_t g_txop_queue_status[3];

int lmacRequestTxopQueue(uint8_t ac)
{
    uint8_t queue;

    if (g_txop_queue_status[0] != 0) {
        queue = 0;
    } else if (g_txop_queue_status[1] != 0) {
        queue = 1;
    } else if (g_txop_queue_status[2] != 0) {
        queue = 2;
    } else {
        return 0;
    }

    g_txop_queue_status[queue] = 0;
    our_instances_ptr[sizeof(struct lmac_ac) * ac +
                      offsetof(struct lmac_ac, txop_queue)] = queue;
    return 1;
}
