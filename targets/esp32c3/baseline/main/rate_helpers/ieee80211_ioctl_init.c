/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *s_wifi_task_hdl;

extern void ic_register_config_cb(void *);
extern void ic_register_timer_post_cb(void *);
extern void *ic_get_pp_hdl(void);
extern void ieee80211_ioctl_process(void *);
extern void ieee80211_timer_process(uint32_t, uint32_t, uint32_t);

int ieee80211_ioctl_init(void)
{
    ic_register_config_cb((void *)ieee80211_ioctl_process);
    ic_register_timer_post_cb((void *)ieee80211_timer_process);
    s_wifi_task_hdl = ic_get_pp_hdl();
    return 0;
}
