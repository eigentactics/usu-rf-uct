/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);
extern void rw_le_pq_ET_init(void);

extern void rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t);

extern void rw_ble_dtm_txptr_init(uint32_t, uint32_t, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_dtm_txevt_refresh(uint32_t, uint32_t, uint32_t);
extern uint32_t GetStopCmd(void);

/* Register-level declaration: the original forwards a0 from phy_printf
   to this tail call and returns whatever the tail call leaves in a0. */
extern uint32_t rf_rw_v9_le_disable(uint32_t);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

static uint32_t __attribute__((used, noinline))
rw_le_pq_testmode_txevt_impl(uint32_t p0, uint32_t p1, uint32_t channel,
                            uint32_t p3, uint32_t p4, uint32_t p5,
                            uint32_t p6, uint32_t p7, uint32_t target)
{
    int log_result;

    phy_printf("RW pq BLE Test_Mode Tx\n");

    if (channel == 0u)
        channel = 37u;
    else if (channel == 12u)
        channel = 38u;
    else if (channel <= 11u)
        channel -= 1u;
    else if (channel <= 38u)
        channel -= 2u;
    else if (channel != 39u)
        channel = 0u;

    rw_le_pq_ET_init();
    rw_le_v9_prep_cs(
        0x3fcd0200u, 28, 1, 1, 1, 0, 1, 0,
        0, 0, 0, p3, p3, 0, 1, 1,
        p0, p1, 0x71764129u, 0x00555555u, channel, 10, 0, 0,
        p4, 0, 0, 0, 0, 0, 0, 0,
        30, 0, 0x3fcd0300u, 1000, 0, 7, 0, 255,
        0, 0xdeadbeefu, 0xbeefu);

    rw_ble_dtm_txptr_init(p5, p6, p7);
    rw_ble_rxptr_init();

    REG32(0x60031018u) |= 0x00000020u;
    REG32(0x60031000u) &= 0xfbffffffu;
    REG32(0x600310d0u) |= 0x00000800u;
    REG32(0x600310d0u) &= 0xffffefffu;
    REG32(0x600310d0u) &= 0xffffdfffu;
    REG32(0x600310d0u) &= 0xffff7fffu;

    uint32_t clock = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(0x3fcd0100u, (clock + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0);

    while (REG32(0x600310d4u) == target) {
    }

    rw_le_v9_wait_4_kick_start();
    phy_printf("DTM tx start!\n");

    for (;;) {
        rw_le_v9_error_print();
        rw_le_pq_dtm_txevt_refresh(0x3fcd0100u, 1, 0);

        if (REG32(0x600310d4u) == target) {
            REG32(0x60031000u) |= 0x04000000u;
            log_result = phy_printf("%d package done!\n", (int32_t)target);
            REG32(0x600310d0u) &= 0xfffff7ffu;
            REG32(0x600310d0u) |= 0x00000800u;
            break;
        }

        if (GetStopCmd() == 0u) {
            REG32(0x60031000u) |= 0x04000000u;
            log_result = phy_printf("rw done! %d\n",
                                    (int32_t)REG32(0x600310d4u));
            break;
        }
    }

    return rf_rw_v9_le_disable((uint32_t)log_result);
}

/* The retail entry reads a ninth word at incoming sp+0 despite the
   eight-argument prototype. Leave sp and a0–a7 intact so the helper
   receives that word as its ninth RV32 argument. Callers must supply it
   for a defined target count. */
uint32_t __attribute__((naked))
rw_le_pq_testmode_txevt(uint32_t p0, uint32_t p1, uint32_t p2, uint32_t p3,
                       uint32_t p4, uint32_t p5, uint32_t p6, uint32_t p7)
{
    __asm__ volatile ("tail rw_le_pq_testmode_txevt_impl");
}
