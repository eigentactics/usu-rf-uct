/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct raw_pcb;
struct netif;

extern struct raw_pcb *_ZL9s_raw_pcb;
extern struct netif *_ZL7s_netif;

extern void raw_remove(struct raw_pcb *pcb);
extern void netif_set_status_callback(struct netif *netif,
                                      void (*callback)(struct netif *));

uint32_t _ZL18infra_if_do_deinitPv(void)
{
    raw_remove(_ZL9s_raw_pcb);
    _ZL9s_raw_pcb = 0;

    netif_set_status_callback(_ZL7s_netif, 0);
    _ZL7s_netif = 0;

    return 0;
}
