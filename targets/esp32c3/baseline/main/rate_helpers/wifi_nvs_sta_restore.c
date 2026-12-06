/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int wifi_nvs_sta_restore(void)
{
    wifi_log(1u, 2u, 2u, "sta restore TBC\n");
    return 0;
}
