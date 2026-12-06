/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

extern int wifi_init_completed(void);
extern void ic_get_promis_ctrl_filter(void *);

int esp_wifi_get_promiscuous_ctrl_filter(void *filter)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (filter == NULL)
        return 0x102;

    ic_get_promis_ctrl_filter(filter);
    return 0;
}
