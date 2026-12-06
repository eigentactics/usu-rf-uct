/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void two_way_path_act(void *model, void *ctx, void *buf, uint32_t op);

void two_way_path_set(void *model, void *ctx, void *buf)
{
    two_way_path_act(model, ctx, buf, 0x8094U);
}
