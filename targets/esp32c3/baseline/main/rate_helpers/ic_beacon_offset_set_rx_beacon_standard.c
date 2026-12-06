/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **ptr_beacon_offset_funcs;

void ic_beacon_offset_set_rx_beacon_standard(uint8_t standard)
{
    void *entry = ptr_beacon_offset_funcs[7];

    if (entry != 0)
        ((void (*)(uint8_t))entry)(standard);
}
