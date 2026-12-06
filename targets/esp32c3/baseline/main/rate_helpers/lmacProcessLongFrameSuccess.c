/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void lmacProcessLongFrameSuccess(void *arg)
{
    uint8_t *p = arg;
    uint8_t saved = p[9];

    p[12] = 0;
    p[8] = saved;
}
