/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void pm_coex_schm_process(void *);

int wifi_on_coex_schm_phase_process(void *arg)
{
    pm_coex_schm_process(arg);
    return 0;
}
