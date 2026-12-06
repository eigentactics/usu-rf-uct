/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sdk_cfg_mask[];

typedef uint32_t mask_word_t __attribute__((__may_alias__));

uint32_t sdk_config_set_mask(uint32_t mask)
{
    *(mask_word_t *)(void *)sdk_cfg_mask = mask;
    return mask;
}
