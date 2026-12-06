/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct raw_pcb;
struct netif;

extern struct raw_pcb *s_raw_pcb;
extern struct netif *s_netif;
extern uint8_t s_netif_ra_enabled;

extern void raw_remove(struct raw_pcb *pcb);
extern void netif_set_status_callback(struct netif *netif,
                                      void (*callback)(struct netif *));

uint32_t second_netif_do_deinit(void)
{
    raw_remove(s_raw_pcb);

    struct netif *netif = s_netif;
    s_raw_pcb = 0;
    netif_set_status_callback(netif, 0);

    s_netif_ra_enabled = 0;
    return 0;
}
