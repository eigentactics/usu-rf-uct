/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];

/* Model the calls at the RV32 ABI boundary: a0 flows from the first
 * call into the second and is the return value on the nonzero path. */
extern uint32_t phy_2480m_opt(uint32_t);
extern uint32_t tx_2400_opt(uint32_t);
extern uint32_t rom2_ulp_ext_code_set(uint32_t, uint32_t);

uint32_t rftest_optimize(void)
{
    *(volatile uint32_t *)(uintptr_t)0x6001cd04u = 0x51510556u;
    *(volatile uint32_t *)(uintptr_t)0x6001cd08u = 0x51510556u;

    uint32_t a0 = phy_2480m_opt(0u);
    a0 = tx_2400_opt(a0);

    if (phy_param[0x9f] == 0u)
        return rom2_ulp_ext_code_set(1u, 128u);

    return a0;
}
