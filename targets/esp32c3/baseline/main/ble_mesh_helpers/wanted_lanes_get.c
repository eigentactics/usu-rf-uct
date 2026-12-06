/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wanted_lanes_act(void *model, void *ctx, void *buf, uint32_t op);

void wanted_lanes_get(void *model, void *ctx, void *buf)
{
    wanted_lanes_act(model, ctx, buf, 0x8090U);
}
