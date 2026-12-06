/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>

extern void ic_set_promis_ctrl_filter(void *);

int wifi_set_promis_ctrl_filter_process(void *arg)
{
    void *filter;
    memcpy(&filter, (const unsigned char *)arg + 12, sizeof filter);
    ic_set_promis_ctrl_filter(filter);
    return 0;
}
