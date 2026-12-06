/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void directed_ctl_net_transmit_act(void *model, void *ctx, void *buf, uint32_t op);

void directed_ctl_net_transmit_get(void *model, void *ctx, void *buf)
{
    directed_ctl_net_transmit_act(model, ctx, buf, 0x80ab);
}
