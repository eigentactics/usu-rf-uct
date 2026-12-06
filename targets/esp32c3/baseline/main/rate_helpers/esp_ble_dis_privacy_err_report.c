/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_dis_privacy_err_report_impl(uint32_t a0);

uint32_t esp_ble_dis_privacy_err_report(uint32_t a0)
{
    return btdm_dis_privacy_err_report_impl(a0);
}
