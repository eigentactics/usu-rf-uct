/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

extern void **g_osi_funcs_p;
extern void *g_intr_lock_mux;
extern void *g_wifi_global_lock;
extern void *mac_list_lock;

extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_menuconfig_init(const void *);
extern int misc_nvs_init(void);
extern int ic_create_wifi_task(void);
extern int ieee80211_ioctl_init(void);
extern void wifi_deinit_in_caller_task(void);

typedef void *(*lock_create_fn)(void);

int wifi_init_in_caller_task(const void *config)
{
    int result = 257;

    if (g_intr_lock_mux == NULL) {
        g_intr_lock_mux = ((lock_create_fn)g_osi_funcs_p[32 / 4])();
        if (g_intr_lock_mux == NULL)
            goto fail;
    }

    if (g_wifi_global_lock == NULL) {
        g_wifi_global_lock = ((lock_create_fn)g_osi_funcs_p[76 / 4])();
        if (g_wifi_global_lock == NULL) {
            wifi_log(1, 1, 2, "init failed to wifi global lock");
            goto fail;
        }
    }

    if (mac_list_lock == NULL) {
        mac_list_lock = ((lock_create_fn)g_osi_funcs_p[72 / 4])();
        if (mac_list_lock == NULL)
            goto fail;
    }

    result = wifi_menuconfig_init(config);
    if (result != 0)
        goto fail;

    result = misc_nvs_init();
    if (result != 0)
        goto fail;

    result = ic_create_wifi_task();
    if (result != 0)
        goto fail;

    result = ieee80211_ioctl_init();
    if (result == 0)
        return result;

fail:
    wifi_deinit_in_caller_task();
    return result;
}
