/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

extern void **g_osi_funcs_p;
extern void *g_intr_lock_mux;
extern void *mac_list_lock;

extern void ieee80211_ioctl_deinit(void);
extern void ic_delete_wifi_task(void);
extern void misc_nvs_deinit(void);

typedef void (*lock_delete_fn)(void *);

int wifi_deinit_in_caller_task(void)
{
    ieee80211_ioctl_deinit();
    ic_delete_wifi_task();
    misc_nvs_deinit();

    void *lock = g_intr_lock_mux;
    if (lock != NULL) {
        ((lock_delete_fn)g_osi_funcs_p[36 / sizeof(void *)])(lock);
        g_intr_lock_mux = NULL;
    }

    lock = mac_list_lock;
    if (lock != NULL) {
        ((lock_delete_fn)g_osi_funcs_p[80 / sizeof(void *)])(lock);
        mac_list_lock = NULL;
    }

    return 0;
}
