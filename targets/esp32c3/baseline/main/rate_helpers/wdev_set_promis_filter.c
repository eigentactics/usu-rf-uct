/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/wdev.h"

extern void wdev_set_promis_misc_pkt(uint32_t);

int wdev_set_promis_filter(const void *filter)
{
    memcpy(&wDevCtrl.promis_filter, filter, sizeof wDevCtrl.promis_filter);
    wdev_set_promis_misc_pkt(1);
    return 0;
}
