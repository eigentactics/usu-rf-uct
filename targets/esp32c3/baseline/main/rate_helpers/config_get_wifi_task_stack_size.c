/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

uint32_t config_get_wifi_task_stack_size(void)
{
    return (uint32_t)g_wifi_menuconfig.wifi_task_stack_size;
}
