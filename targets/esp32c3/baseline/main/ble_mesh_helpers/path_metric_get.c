/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void path_metric_act(void *model, void *ctx, void *buf, uint32_t op);

void path_metric_get(void *model, void *ctx, void *buf)
{
    path_metric_act(model, ctx, buf, 0x807eU);
}
