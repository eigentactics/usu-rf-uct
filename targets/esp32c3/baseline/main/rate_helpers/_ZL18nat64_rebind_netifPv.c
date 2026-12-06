/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct esp_netif_obj;
struct netif;
struct raw_pcb;

extern struct esp_netif_obj *esp_openthread_get_backbone_netif(void);
extern struct netif *to_underlying_lwip_netif(struct esp_netif_obj *);
extern void raw_bind_netif(struct raw_pcb *, const struct netif *);
extern void netif_set_up(struct netif *);

extern struct raw_pcb *_ZL18s_backbone_raw_pcb;
extern struct raw_pcb *_ZL23s_backbone_icmp_raw_pcb;
extern struct netif _ZL13s_nat64_netif;

uint32_t _ZL18nat64_rebind_netifPv(void)
{
    struct esp_netif_obj *backbone = esp_openthread_get_backbone_netif();
    struct netif *lwip_netif = to_underlying_lwip_netif(backbone);

    raw_bind_netif(_ZL18s_backbone_raw_pcb, lwip_netif);
    raw_bind_netif(_ZL23s_backbone_icmp_raw_pcb, lwip_netif);
    netif_set_up(&_ZL13s_nat64_netif);

    return 0;
}
