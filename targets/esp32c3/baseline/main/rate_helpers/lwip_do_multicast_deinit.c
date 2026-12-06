/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct raw_pcb;

extern struct raw_pcb *s_udp_send_pcb;
extern struct raw_pcb *s_icmp_send_pcb;

extern void raw_remove(struct raw_pcb *pcb);
extern void free_all_netif_listener_list(void);

uint32_t lwip_do_multicast_deinit(void)
{
    struct raw_pcb *pcb = s_udp_send_pcb;
    if (pcb)
        raw_remove(pcb);

    pcb = s_icmp_send_pcb;
    if (pcb)
        raw_remove(pcb);

    free_all_netif_listener_list();
    return 0;
}
