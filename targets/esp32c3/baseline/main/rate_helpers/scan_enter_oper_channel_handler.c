/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void scan_next_channel(void);

void scan_enter_oper_channel_handler(uint32_t arg0, uint32_t arg1)
{
    (void)arg0;

    if (arg1 == 4u) {
        wifi_log(1u, 8u, 4u, "scan is cancelled");
    } else {
        scan_next_channel();
    }
}
