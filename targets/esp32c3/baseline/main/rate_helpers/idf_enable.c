/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t short_log_en;

void idf_enable(uint32_t value)
{
    short_log_en = (uint8_t)value;
}
