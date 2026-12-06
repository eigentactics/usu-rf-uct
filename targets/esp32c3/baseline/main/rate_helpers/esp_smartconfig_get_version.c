/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t SC_VERSION[];

uint32_t esp_smartconfig_get_version(void)
{
    return (uint32_t)(uintptr_t)SC_VERSION;
}
