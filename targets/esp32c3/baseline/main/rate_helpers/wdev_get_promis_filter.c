/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/wdev.h"

/* Bind to memcpy without letting the compiler inline it as a builtin. */
extern void *wdev_memcpy(void *, const void *, size_t) __asm__("memcpy");

int wdev_get_promis_filter(void *filter)
{
    wdev_memcpy(filter, &wDevCtrl.promis_filter, sizeof wDevCtrl.promis_filter);
    return 0;
}
