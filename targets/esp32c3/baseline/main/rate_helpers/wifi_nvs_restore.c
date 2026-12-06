/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_nvs_load(int);

int wifi_nvs_restore(void)
{
    (void)wifi_nvs_load(1);
    return 0;
}
