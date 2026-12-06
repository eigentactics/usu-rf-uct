/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int s_wifi_init_state;
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);

int wifi_init_completed(void)
{
    if (wifi_api_lock() != 0)
        return 0;

    int completed = (s_wifi_init_state == 3);
    (void)wifi_api_unlock();
    return completed;
}
