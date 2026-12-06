/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_rx_per_syncw_init(uint32_t, uint32_t, uint32_t);
extern void rw_le_v9_rx_per_syncw_service_polling(void);
extern void cmd_polling_attach(uint32_t, uint32_t, void (*)(void), uint32_t);
extern int phy_printf(const char *, ...);

uint32_t rw_le_v9_rx_per_syncw_polling(uint32_t a0, uint32_t a1, uint32_t a2)
{
    rw_le_v9_rx_per_syncw_init(a0, a1, a2);
    cmd_polling_attach(0, 0, rw_le_v9_rx_per_syncw_service_polling, 0);
    return (uint32_t)phy_printf("RW LE V9 RX PER\n");
}
