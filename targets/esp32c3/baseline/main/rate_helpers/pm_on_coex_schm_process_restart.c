/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int pm_coex_schm_process_restart(void);

int pm_on_coex_schm_process_restart(void)
{
    return pm_coex_schm_process_restart();
}
