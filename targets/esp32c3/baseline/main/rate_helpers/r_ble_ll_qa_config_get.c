/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t g_ble_ext_config[36];

__attribute__((section(C3_BTDM_SECTION(".iram1.1", ".text.r_ble_ll_qa_config_get"))))
uint32_t r_ble_ll_qa_config_get(void)
{
    return (uint32_t)(uintptr_t)&g_ble_ext_config[0];
}
