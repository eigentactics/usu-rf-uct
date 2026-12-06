/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t esp_ble_enable_scan_continue(void)
{
    /* The original returns with the incoming value of a0 unchanged. */
    __asm__ volatile ("ret");
}
