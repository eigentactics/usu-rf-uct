/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void ic_ebuf_recycle_rx(void *);

void wifi_recycle_rx_pkt(void *pkt)
{
    ic_ebuf_recycle_rx(pkt);
}
