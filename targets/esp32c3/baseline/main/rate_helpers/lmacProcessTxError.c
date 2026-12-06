/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void lmacProcessAckTimeout(void *, uint32_t);
extern void lmacProcessCtsTimeout(void *, uint32_t);

/* Call-site ABI: collision gets the resolved AC in a0; the security
 * error handler gets the AC pointer in a0 and the original queue in a1.
 */
extern void lmacProcessCollision(void *);
extern void lmacProcessTxseckiderr(void *, uint32_t);

void lmacProcessTxError(uint8_t queue, uint32_t error, uint32_t detail)
{
    uint32_t ac = queue;

    if (queue == 10) {
        const uint8_t *descriptor;
        uint32_t word;

        memcpy(&descriptor, (const uint8_t *)our_tx_eb[0] + 44,
               sizeof descriptor);
        memcpy(&word, descriptor + 4, sizeof word);
        ac = (word >> 4) & 15u;
    }

    wifi_assert(ac < LMAC_AC_NUM, "lmac.c", "lmacProcessTxError", 0x809u);

    uint8_t *instances = our_instances_ptr;

    switch (error) {
    case 192: {
        struct lmac_ac *instance = (struct lmac_ac *)(instances +
                                   sizeof(struct lmac_ac) * ac);
        instance->state = LMAC_AC_STATE_ERROR;
        if (detail == 0)
            lmacProcessTxseckiderr(instance, queue);
        return;
    }

    case 0:
        lmacProcessCtsTimeout((void *)(uintptr_t)queue, detail);
        return;

    case 1:
    case 3:
    case 4:
    case 5:
        if (detail == 0) {
            lmacProcessCollision((void *)(uintptr_t)ac);
            return;
        }
        detail = 1;
        break;

    default:
        break;
    }

    lmacProcessAckTimeout((void *)(uintptr_t)queue, detail);
}
