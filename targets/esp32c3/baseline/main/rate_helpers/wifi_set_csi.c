/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ic_set_csi(uint8_t);

int wifi_set_csi(void *arg)
{
    return ic_set_csi(((const unsigned char *)arg)[8] != 0);
}
