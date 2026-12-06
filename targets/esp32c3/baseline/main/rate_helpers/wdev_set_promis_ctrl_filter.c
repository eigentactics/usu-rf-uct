/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* Bind this reference to the original .LANCHOR12 storage in wdev.o.
 * The symbol must be made link-visible because it is local in the archive.
 */
extern uint32_t g_wdev_last_desc_reset;
extern void wdev_set_promis_ctrl_pkt(uint32_t);

/* Use a separate C identifier so the compiler retains the memcpy call. */
extern void *copy_filter_bytes(void *, const void *, size_t) __asm__("memcpy");

int wdev_set_promis_ctrl_filter(const void *filter)
{
    copy_filter_bytes(&g_wdev_last_desc_reset, filter, 4);
    wdev_set_promis_ctrl_pkt(1);
    return 0;
}
