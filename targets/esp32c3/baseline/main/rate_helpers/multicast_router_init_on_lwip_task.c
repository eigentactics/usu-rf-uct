/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_netif_listener_lists[];
extern uint8_t s_udp_send_pcb[];
extern uint8_t s_icmp_send_pcb[];

struct raw_pcb;
struct netif;
struct ip6_addr;

extern struct raw_pcb *raw_new_ip_type(uint8_t type, uint8_t protocol);
extern struct netif *esp_openthread_get_lwip_backbone_netif(void);
extern int8_t mld6_joingroup_netif(struct netif *netif,
                                 const struct ip6_addr *group);
extern void lwip_do_multicast_deinit(void *arg);

struct group_address {
    uint32_t words[4];
    uint32_t zone_and_padding;
    uint8_t type;
    uint8_t padding[3];
};

uint32_t multicast_router_init_on_lwip_task(void)
{
    const uint8_t *listener;
    __builtin_memcpy(&listener, s_netif_listener_lists, sizeof listener);

    struct raw_pcb *udp = raw_new_ip_type(6, 17);
    __builtin_memcpy(s_udp_send_pcb, &udp, sizeof udp);
    uint32_t result = udp == 0 ? 257u : 0u;

    struct raw_pcb *icmp = raw_new_ip_type(6, 58);
    __builtin_memcpy(s_icmp_send_pcb, &icmp, sizeof icmp);
    if (icmp == 0)
        result = 257u;

    while (listener != 0 && result == 0) {
        struct netif *netif;
        __builtin_memcpy(&netif, listener, sizeof netif);

        if (netif == esp_openthread_get_lwip_backbone_netif()) {
            __builtin_memcpy(&netif, listener, sizeof netif);

            struct group_address all_routers = {
                {0x000002ffu, 0u, 0u, 0x02000000u}, 0u, 6u, {0}
            };
            if (mld6_joingroup_netif(
                    netif, (const struct ip6_addr *)&all_routers) != 0) {
                result = UINT32_MAX;
            } else {
                struct group_address all_mldv2_routers = {
                    {0x000002ffu, 0u, 0u, 0x16000000u}, 0u, 6u, {0}
                };
                if (mld6_joingroup_netif(
                        netif,
                        (const struct ip6_addr *)&all_mldv2_routers) != 0)
                    result = UINT32_MAX;
            }
        }

        const uint8_t *next;
        __builtin_memcpy(&next, listener + 8, sizeof next);
        listener = next;
    }

    if (result != 0)
        lwip_do_multicast_deinit(0);

    return result;
}
