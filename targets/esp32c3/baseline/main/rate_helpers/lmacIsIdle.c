/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

int lmacIsIdle(uint8_t ac)
{
    return our_instances_ptr[sizeof(struct lmac_ac) * ac +
                             offsetof(struct lmac_ac, state)] == 0;
}
