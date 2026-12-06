/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_deinit(void);

int wifi_deinit_process(void *arg)
{
    (void)arg;
    return wifi_deinit();
}
