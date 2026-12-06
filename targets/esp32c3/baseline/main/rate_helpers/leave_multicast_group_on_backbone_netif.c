/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *esp_openthread_get_lwip_backbone_netif(void);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern uint32_t send_mldv2_joinleave_netif(void *netif, uint32_t group,
                                          uint32_t join);

uint32_t leave_multicast_group_on_backbone_netif(uint32_t excluded_netif,
                                               uint32_t group)
{
    void *netif = esp_openthread_get_lwip_backbone_netif();

    if ((uintptr_t)netif == excluded_netif)
        return 0;

    if (netif != 0 && (((const unsigned char *)netif)[527] & 0x05u) == 0x05u)
        return send_mldv2_joinleave_netif(netif, group, 0);

    uint32_t timestamp = esp_log_timestamp();
    esp_log(2, "OPENTHREAD", "W (%lu) %s: Skip multicast leave on unavailable backbone netif\n", timestamp, "OPENTHREAD");
    return 0;
}
