/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_wifi_stop_in_progress;
extern int offchan_in_progress(void);
extern void chm_cancel_op(uint8_t);
extern int scan_cancel(void);
extern void _do_wifi_stop(uint8_t);

void wifi_stop_old_mode(uint8_t old_mode, uint8_t new_mode)
{
    s_wifi_stop_in_progress = 1;

    int op = offchan_in_progress();
    if (op != 0)
        chm_cancel_op((uint8_t)op);

    (void)scan_cancel();

    if ((old_mode & 0xfdu) == 1u && (new_mode & 0xfdu) != 1u)
        _do_wifi_stop(1);

    if ((uint8_t)(old_mode - 2) <= 1u &&
        (uint8_t)(new_mode - 2) > 1u)
        _do_wifi_stop(2);

    s_wifi_stop_in_progress = 0;
}
