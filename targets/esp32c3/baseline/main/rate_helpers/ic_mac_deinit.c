/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t hal_mac_deinit(void);

int ic_mac_deinit(void)
{
    (void)hal_mac_deinit();
    return 0;
}
