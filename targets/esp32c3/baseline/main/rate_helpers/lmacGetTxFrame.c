/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/lmac.h"

void *lmacGetTxFrame(uint8_t index)
{
    const struct lmac_ac *ac = (const struct lmac_ac *)(our_instances_ptr +
                               (size_t)index * sizeof(struct lmac_ac));

    if (ac->state == 0)
        return NULL;

    return ac->frame;
}
