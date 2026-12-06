/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tx_queue;
extern uint8_t tx_contin_fcc_en;

extern uint32_t Plcp0AddrGet(void *);
extern uint32_t ConfAddrGet(void *);
extern uint32_t flash_test_run(uint32_t);
extern int phy_printf(const char *, ...);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t tx_a_frame(void *queue)
{
    uint32_t plcp = Plcp0AddrGet(queue);
    uint32_t conf = ConfAddrGet(queue);
    uint32_t result = conf;

    tx_queue = (uint32_t)(uintptr_t)queue;

    REG32(0x60033c34u) |= 2u;
    REG32(0x60033c40u) |= 3u;
    REG32(conf) = (REG32(conf) & 0xffc00fffu) | 0x00001000u;
    REG32(plcp) |= 0xc0000000u;

    uint32_t start = REG32(0x60035000u);

    for (;;) {
        if (REG32(0x60033c3cu) & 2u)
            return result;

        result = flash_test_run(0x1000u);
        if (*(volatile uint8_t *)&tx_contin_fcc_en != 0)
            continue;

        uint32_t now = REG32(0x60035000u);
        if ((uint32_t)(now - start) <= 0x7a11fu)
            continue;

        phy_printf("tx is blocked! ");

        unsigned int plcp_value = REG32(plcp);
        unsigned int conf_value = REG32(conf);
        phy_printf("plcp0:0x%x conf:0x%x\n", plcp_value, conf_value);

        unsigned int col = REG32(0x60033ca8u);
        unsigned int block = REG32(0x60033ca0u);
        unsigned int diag3 = REG32(0x60033d84u);
        unsigned int bb = REG32(0x6001d008u);
        return (uint32_t)phy_printf(
            "time:0x%x col:0x%x block:0x%x diag3:0x%x bb:0x%x\n",
            (unsigned int)now, col, block, diag3, bb);
    }
}
