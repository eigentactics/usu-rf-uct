/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* The separate timer the beacon monitor arms for each expected TBTT. */
extern struct pm_timer beacon_monitor_data_0;
extern void pm_beacon_monitor_tbtt_timeout(void *arg);

void pm_beacon_monitor_init(void)
{
    const struct pm_beacon_monitor_config *const config = &g_pm_cfg.beacon_monitor;

    g_pm.beacon_monitor_enable = config->enable;
    if (config->enable) {
        g_pm.beacon_monitor_loss_extension = 0;
        g_pm.beacon_monitor_loss_timeout = config->loss_timeout;
        g_pm.beacon_monitor_loss_threshold = config->loss_threshold;
        g_pm.beacon_monitor_delta_intr_early = config->delta_intr_early;
        g_pm.beacon_monitor_delta_loss_timeout = config->delta_loss_timeout;
    }
    g_pm.beacon_monitor_tbtt_timer = &beacon_monitor_data_0;
    g_osi_funcs_p->_timer_setfn(&beacon_monitor_data_0,
                                pm_beacon_monitor_tbtt_timeout, &g_pm);
}
