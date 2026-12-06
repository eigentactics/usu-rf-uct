/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_init_completed(void);
extern void ic_beacon_offset_configure(void *);

int esp_wifi_beacon_offset_configure(void *config)
{
    if (!wifi_init_completed())
        return 0x3001;

    ic_beacon_offset_configure(config);
    return 0;
}
