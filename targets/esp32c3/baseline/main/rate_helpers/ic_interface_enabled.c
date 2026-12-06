/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

uint32_t ic_interface_enabled(uint32_t interface)
{
    const volatile uint8_t *flags = &wDevCtrl.ifx_enabled;

    return ((uint32_t)*flags >> (interface & 31u)) & 1u;
}
