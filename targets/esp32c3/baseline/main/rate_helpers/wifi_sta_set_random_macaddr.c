/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_get_rand_macaddr(uint8_t *);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern void wifi_log(int, int, int, const char *, ...);

void wifi_sta_set_random_macaddr(void)
{
    uint8_t mac[6];

    wifi_get_rand_macaddr(mac);
    wifi_sta_change_mac_internal(mac, 1);
    wifi_log(1, 8, 3, "Generated random MAC: %02x:%02x:%02x:%02x:%02x:%02x",
             (unsigned int)mac[0], (unsigned int)mac[1],
             (unsigned int)mac[2], (unsigned int)mac[3],
             (unsigned int)mac[4], (unsigned int)mac[5]);
}
