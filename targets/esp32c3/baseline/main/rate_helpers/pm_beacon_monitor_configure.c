/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pm.h"

void pm_beacon_monitor_configure(const struct pm_wifi_beacon_monitor_config *config)
{
    struct pm_beacon_monitor_config *const monitor = &g_pm_cfg.beacon_monitor;

    monitor->enable = config->monitor.enable;
    if (!monitor->enable)
        return;
    monitor->loss_timeout = config->monitor.loss_timeout;
    monitor->loss_threshold = config->monitor.loss_threshold;
    monitor->delta_intr_early = config->monitor.delta_intr_early;
    monitor->delta_loss_timeout = config->monitor.delta_loss_timeout;
    g_pm_cfg.beacon_drop = (uint8_t)config->beacon_drop;
}
