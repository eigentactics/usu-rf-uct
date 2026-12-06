/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void **ptr_beacon_offset_funcs;

void ic_beacon_offset_configure(void *config)
{
    void (*configure)(void *) = (void (*)(void *))ptr_beacon_offset_funcs[5];

    if (configure)
        configure(config);
}
