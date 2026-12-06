/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);

int esf_buf_recycle_default_handler(uint32_t arg)
{
    wifi_log(6, 1024, 1, "ebuf_free: invalid type=%d", (unsigned int)arg);
    return 0;
}
