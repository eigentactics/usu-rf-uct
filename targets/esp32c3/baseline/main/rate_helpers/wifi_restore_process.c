/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void misc_nvs_restore(void);
extern void wifi_nvs_restore(void);

int wifi_restore_process(void *arg)
{
    (void)arg;
    misc_nvs_restore();
    wifi_nvs_restore();
    return 0;
}
