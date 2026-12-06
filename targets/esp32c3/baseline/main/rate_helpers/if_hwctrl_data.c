/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"

struct ic_if_ctrl if_ctrl[IC_IF_NUM] = {0};
uint8_t s_is_6m = 0;
