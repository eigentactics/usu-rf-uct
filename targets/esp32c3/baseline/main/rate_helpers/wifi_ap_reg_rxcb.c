/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *ap_rxcb;

void wifi_ap_reg_rxcb(void *rxcb)
{
    ap_rxcb = rxcb;
}
