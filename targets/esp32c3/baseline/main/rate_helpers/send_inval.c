/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int send_inval(uint8_t *buf, int category, int action, void *arg)
{
    (void)buf;
    (void)category;
    (void)action;
    (void)arg;
    return -1;
}
