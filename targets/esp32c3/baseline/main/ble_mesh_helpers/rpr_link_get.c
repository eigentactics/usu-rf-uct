/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void send_rpr_srv_link_status(void *model, void *ctx, uint8_t status);

void rpr_link_get(void *model, void *ctx, void *buf)
{
    (void)buf;
    send_rpr_srv_link_status(model, ctx, 0);
}
