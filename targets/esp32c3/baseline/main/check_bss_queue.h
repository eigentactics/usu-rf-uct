/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

bool check_bss_queue_self_test(bool populated, bool require_later);
uint32_t check_bss_queue_call_count(void);
