/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int offchan_trigger_in_progress(uint8_t);
extern void chm_cancel_op(uint8_t);

int wifi_offchan_cancel_process(void *arg)
{
    int result = offchan_trigger_in_progress(((const uint8_t *)arg)[8]);

    if (result != 0)
        chm_cancel_op((uint8_t)result);

    return 0;
}
