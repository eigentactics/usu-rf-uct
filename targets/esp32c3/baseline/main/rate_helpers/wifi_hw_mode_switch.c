/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_hw_start(int);
extern void wifi_hw_stop(int);

void wifi_hw_mode_switch(uint32_t old_mode, uint32_t new_mode)
{
    switch (new_mode) {
    case 0:
        wifi_hw_start(3);
        if (old_mode == 1 || old_mode == 3)
            wifi_hw_stop(0);
        if (old_mode == 2 || old_mode == 3)
            wifi_hw_stop(1);
        break;

    case 1:
        if (old_mode == 0) {
            wifi_hw_start(0);
            wifi_hw_stop(3);
        } else if (old_mode == 2) {
            wifi_hw_start(0);
            wifi_hw_stop(1);
        } else if (old_mode == 3) {
            wifi_hw_stop(1);
        }
        break;

    case 2:
        if (old_mode == 0) {
            wifi_hw_start(1);
            wifi_hw_stop(3);
        } else if (old_mode == 1) {
            wifi_hw_start(1);
            wifi_hw_stop(0);
        } else if (old_mode == 3) {
            wifi_hw_stop(0);
        }
        break;

    case 3:
        if (old_mode == 0) {
            wifi_hw_start(0);
            wifi_hw_start(1);
            wifi_hw_stop(3);
        } else if (old_mode == 1) {
            wifi_hw_start(1);
        } else if (old_mode == 2) {
            wifi_hw_start(0);
        }
        break;
    }
}
