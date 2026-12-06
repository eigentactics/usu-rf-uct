/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/beacon_offset.h"

struct pm_beacon_offset_funcs *ptr_beacon_offset_funcs;
struct pm_beacon_offset_config s_pm_beacon_offset_config;
struct pm_beacon_offset s_pm_beacon_offset;
uint32_t s_pm_bcn_prev_last_tbtt_time;
uint32_t s_pm_bcn_total_tbtt_count;
