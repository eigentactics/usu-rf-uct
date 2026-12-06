/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_init_completed(void);
extern void ic_get_promis_filter(void *);

int esp_wifi_get_promiscuous_filter(void *filter)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (!filter)
        return 0x102;

    ic_get_promis_filter(filter);
    return 0;
}
