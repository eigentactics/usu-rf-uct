/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Bind this reference to the original .LANCHOR0 storage when linking.
 * If .LANCHOR0 is object-local, expose that address through a link-visible
 * alias and use the alias as the assembler name below.
 */
extern volatile uint8_t qa_test_enable_byte __asm__("w59_lld_adv_LANCHOR0");

uint32_t ble_ll_qa_test_enable(uint32_t enable)
{
    uint32_t bit = enable & 1u;
    qa_test_enable_byte = (uint8_t)bit;
    return bit;
}
