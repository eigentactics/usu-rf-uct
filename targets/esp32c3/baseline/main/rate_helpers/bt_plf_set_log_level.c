/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];

typedef uint32_t log_level_word_t __attribute__((__may_alias__));

uint32_t bt_plf_set_log_level(uint32_t level)
{
    *(log_level_word_t *)(void *)g_bt_plf_log_level = level;
    return level;
}
