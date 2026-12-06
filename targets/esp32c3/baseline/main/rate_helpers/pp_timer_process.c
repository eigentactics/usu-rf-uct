/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "pp/timer.h"

extern pp_timer_post_cb_t s_timer_post;

int pp_timer_process(uint32_t timer_id, void *arg)
{
    pp_timer_post_cb_t post = s_timer_post;

    if (post == NULL)
        return -1;

    return post(8, timer_id, arg);
}
