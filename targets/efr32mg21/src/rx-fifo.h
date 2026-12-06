/*
 * Reconstructed EFR32xG21 RAIL RX FIFO data layout.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#ifndef EFR32_RX_FIFO_H
#define EFR32_RX_FIFO_H

#include <stddef.h>
#include <stdint.h>

struct rx_packet_info {
    volatile uint8_t status;
    volatile uint16_t length;
    volatile uint16_t first_length;
    uint8_t *volatile first;
    uint8_t *volatile second;
    volatile uint8_t filter_mask;
};

_Static_assert(offsetof(struct rx_packet_info, first) == 8, "first portion ABI");
_Static_assert(offsetof(struct rx_packet_info, filter_mask) == 16, "filter mask ABI");

typedef uint16_t rx_halfword_t __attribute__((may_alias));
typedef uint32_t rx_word_t __attribute__((may_alias));

#define RX_HALFWORD(base, offset) (*(volatile rx_halfword_t *)((uintptr_t)(base) + (offset)))
#define RX_WORD(base, offset) (*(volatile rx_word_t *)((uintptr_t)(base) + (offset)))
#define RX_BYTE(base, offset) (*(volatile uint8_t *)((uintptr_t)(base) + (offset)))

#define BUFC_BASE UINT32_C(0x54004000)
#define BUFC_SET UINT32_C(0x54005000)
#define BUFC_CLEAR UINT32_C(0x54006000)
#define RAC_BASE UINT32_C(0xb8020000)
#define RAC_CLEAR UINT32_C(0xb8022000)
#define NVIC UINT32_C(0xe000e100)

extern uint8_t *volatile RAIL_ActiveHandle;
extern volatile uintptr_t sli_rail_101f4b3f7ec22758e9c3af4867b037bf;

#endif
