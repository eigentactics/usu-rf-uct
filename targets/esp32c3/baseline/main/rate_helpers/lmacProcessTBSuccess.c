/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void lmacEndFrameExchangeSequence(void *, uint8_t, uint8_t);

void lmacProcessTBSuccess(uint8_t ac, uint32_t status)
{
    (void)status;

    wifi_assert(ac < 4u, "lmac.c", "lmacProcessTBSuccess", 669u);

    struct lmac_ac *instance = (struct lmac_ac *)(our_instances_ptr +
                               sizeof(struct lmac_ac) * ac);
    instance->state = LMAC_AC_STATE_COMPLETE;
    lmacEndFrameExchangeSequence(instance, 1u, 0u);
}
