/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_ampdu_buff0_start;
extern uint32_t RX_ampdu_entry0_start;
extern uint32_t RX_ampdu_entrysd0_start;

/* Retail calls mac_buffer_get first with its own argument registers untouched, and the callee reads a0
 * (argfix batch, 2026-12-17): mac_init passes on what it was given. */
extern void mac_buffer_get(void *arg0, void *arg1);
extern void rx_ampdu_buffer_init(uint32_t start, uint32_t size);
extern void rx_ampdu_entry_fresh(uint32_t start, uint32_t count);
extern void rx_ampdu_entrysd_fresh(uint32_t start, uint32_t count);
extern uint32_t rx_buffer_ena(void);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t mac_init(void *arg0, void *arg1)
{
    mac_buffer_get(arg0, arg1);

    REG32(0x60033d14u) |= 0x00000002u;
    while ((REG32(0x60033d14u) & 0x00000001u) == 0u) {
    }

    REG32(0x600330d8u) &= 0xfffffff8u;
    REG32(0x600330dcu) &= 0xfffffff8u;
    REG32(0x600330e0u) &= 0xfffffff8u;
    REG32(0x600330e4u) &= 0xfffffff8u;

    REG32(0x60033c6cu) &= 0xfffffffdu;
    REG32(0x60033c6cu) &= 0xffffffefu;
    REG32(0x60033c6cu) &= 0x7fffffffu;

    REG32(0x60033080u) |= 0x10000000u;
    REG32(0x60033080u) = (REG32(0x60033080u) & 0xffffff00u) | 0x0cu;

    REG32(0x60033c34u) = 0x0000001fu;
    REG32(0x60033040u) = 0x07060504u;
    REG32(0x60033044u) = 0x00000908u;
    REG32(0x60033c60u) = 0x00080000u;
    REG32(0x60033d04u) = 0x04013000u;
    REG32(0x60033d90u) = 0x000c2040u;

    REG32(0x60033c18u) &= 0x7fffffffu;
    REG32(0x60033c6cu) |= 0x00800000u;
    REG32(0x600330d8u) |= 0x00000020u;
    REG32(0x60033080u) &= 0xefffffffu;

    rx_ampdu_buffer_init(RX_ampdu_buff0_start, 4096u);

    REG32(0x60033080u) |= 0x10000000u;
    rx_ampdu_entry_fresh(RX_ampdu_entry0_start, 300u);
    rx_ampdu_entrysd_fresh(RX_ampdu_entrysd0_start, 100u);

    uint32_t result = rx_buffer_ena();
    REG32(0x60033080u) &= 0xefffffffu;
    return result;
}
