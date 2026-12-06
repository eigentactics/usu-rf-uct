/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pm.h"

void pm_noise_check_disable(void)
{
    g_pm.noise_check_enabled = 0;
}
