/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *sta_rxcb;

void wifi_sta_reg_rxcb(void *cb)
{
    sta_rxcb = cb;
}
