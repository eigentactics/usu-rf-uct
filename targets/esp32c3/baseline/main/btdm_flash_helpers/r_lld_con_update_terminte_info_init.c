/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The link must make the original .LANCHOR1 storage visible to this unit. */
extern volatile uint32_t terminate_info_words[] __asm__("w59_lld_con_LANCHOR1");

uint32_t r_lld_con_update_terminte_info_init(uint32_t index)
{
    uint32_t offset = index << 2;
    terminate_info_words[offset >> 2] = 0;
    return offset;
}
