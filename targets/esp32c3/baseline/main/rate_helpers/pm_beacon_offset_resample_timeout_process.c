/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/beacon_offset.h"

extern void pm_on_sample_beacon(void *);

void pm_beacon_offset_resample_timeout_process(void *arg)
{
    pm_on_sample_beacon(arg);
}
