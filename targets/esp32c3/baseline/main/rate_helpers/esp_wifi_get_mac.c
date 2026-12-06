/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int wifi_init_completed(void);
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern void wifi_get_macaddr(uint8_t, uint8_t *);

int esp_wifi_get_mac(uint32_t interface, uint8_t *mac)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (interface > 2u)
        return 0x3004;

    if (mac == NULL)
        return 0x102;

    (void)wifi_api_lock();
    wifi_get_macaddr((uint8_t)interface, mac);
    (void)wifi_api_unlock();

    return 0;
}
