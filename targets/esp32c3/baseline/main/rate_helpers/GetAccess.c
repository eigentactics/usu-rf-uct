/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

void *GetAccess(uint8_t index)
{
    return our_instances_ptr + (uint32_t)index * sizeof(struct lmac_ac);
}
