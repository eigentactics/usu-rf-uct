/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);

void *esf_buf_alloc_dynamic_default_handler(uint32_t type)
{
    wifi_log(6, 1024, 1, "esf_buf_alloc_dynamic: invalid type=%d", type);
    return 0;
}
