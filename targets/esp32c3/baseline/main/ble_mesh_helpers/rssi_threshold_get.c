/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rssi_threshold_act(void *model, void *ctx, void *buf, uint32_t op);

void rssi_threshold_get(void *model, void *ctx, void *buf)
{
    rssi_threshold_act(model, ctx, buf, 0x809fU);
}
