/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wdev_set_promis(uint32_t);

void ic_enable_sniffer(void)
{
    (void)wdev_set_promis(1u);
}
