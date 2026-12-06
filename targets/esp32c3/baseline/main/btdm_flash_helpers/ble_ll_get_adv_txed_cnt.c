/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The link must expose the original .LANCHOR0 address to this object. */
extern const volatile uint32_t adv_anchor_words[] __asm__("w59_lld_adv_LANCHOR0");

uint32_t ble_ll_get_adv_txed_cnt(void)
{
    return adv_anchor_words[3];
}
