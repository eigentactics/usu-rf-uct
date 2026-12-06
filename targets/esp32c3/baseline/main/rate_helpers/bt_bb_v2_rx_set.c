/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_bb_corr_set(uint32_t);
extern void bt_bb_dpo_set(void);
extern void bt_bb_restart_set(void);
extern void bt_bb_target_set(int32_t);
extern void bt_bb_detect_set(void);
extern void bt_bb_gain_set(void);
extern void bt_rx_gain_comp(int32_t, int32_t);
extern void bt_bb_v2_rx_rssi_thresh(int32_t, int32_t);
extern void bt_bb_v2_recorrect(void);
extern void bt_bb_rx_inter_opt(void);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

static void bt_bb_v2_rx_set_impl(uint32_t entry_a0)
    __attribute__((used, noinline, noclone));

static void bt_bb_v2_rx_set_impl(uint32_t entry_a0)
{
    uint32_t value;

    MMIO32(0x60026010u) |= 0x000f000bu;

    value = MMIO32(0x60011008u);
    value = (value & 0xe07fffffu) | ((entry_a0 << 23) & 0x1f800000u);
    MMIO32(0x60011008u) = value;

    bt_bb_corr_set(value);
    bt_bb_dpo_set();
    bt_bb_restart_set();
    bt_bb_target_set(56);
    bt_bb_detect_set();
    bt_bb_gain_set();
    bt_rx_gain_comp(-24, -6);
    bt_bb_v2_rx_rssi_thresh(-100, -110);
    bt_bb_v2_recorrect();

    MMIO32(0x60033c18u) &= 0x7fffffffu;
    MMIO32(0x60011888u) &= 0xdfffffffu;
    MMIO32(0x60011888u) &= 0xfffbffffu;

    value = MMIO32(0x600118a0u);
    MMIO32(0x600118a0u) = (value & 0xcfffffffu) | 0x20000000u;

    value = MMIO32(0x600118a0u);
    MMIO32(0x600118a0u) = (value & 0xffffff00u) | 10u;

    bt_bb_rx_inter_opt();
}

/* The original reads incoming a0 despite the public void prototype. */
__attribute__((naked))
void bt_bb_v2_rx_set(void)
{
    __asm__("tail bt_bb_v2_rx_set_impl");
}
