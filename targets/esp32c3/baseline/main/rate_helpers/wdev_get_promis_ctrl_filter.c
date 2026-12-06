/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/* Backing word for .LANCHOR12; expose it when linking this replacement. */
extern uint32_t g_wdev_last_desc_reset;

/* Use a separate C identifier so the compiler preserves the external call. */
extern void *wdev_copy(void *, const void *, size_t) __asm__("memcpy");

int wdev_get_promis_ctrl_filter(void *filter)
{
    wdev_copy(filter, &g_wdev_last_desc_reset, sizeof g_wdev_last_desc_reset);
    return 0;
}
