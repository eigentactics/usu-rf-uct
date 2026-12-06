/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

void wDev_SetCurChannel(const uint8_t *channel)
{
    wDevCtrl.channel = channel[0];
    wDevCtrl.second_channel = channel[1];
}
