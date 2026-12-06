/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern int ftm_start_initiator_local(void *);

int wifi_ftm_start_initiator_process(void *arg)
{
    void *config;
    memcpy(&config, (const unsigned char *)arg + 12, sizeof config);
    return ftm_start_initiator_local(config);
}
