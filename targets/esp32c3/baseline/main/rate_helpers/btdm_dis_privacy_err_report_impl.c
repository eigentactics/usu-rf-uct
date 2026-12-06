/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t privacy_en[];

uint32_t btdm_dis_privacy_err_report_impl(uint32_t value)
{
    privacy_en[0] = (uint8_t)value;
    return value;
}
