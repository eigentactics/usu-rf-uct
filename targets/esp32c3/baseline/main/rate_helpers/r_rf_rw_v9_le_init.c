/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *sdk_cfg_priv_opts;

extern uint32_t bt_bb_tx_cca_set(uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

typedef const uint8_t *(*rf_config_getter_t)(void);

static const uint8_t *rf_get_config(void)
{
    return ((rf_config_getter_t)r_plf_funcs_p[60])();
}

uint32_t r_rf_rw_v9_le_init(void)
{
    MMIO32(0x60031074u) &= 0xffffdfffu;

    for (uintptr_t addr = 0x60031080u; addr <= 0x6003108cu; addr += 4u) {
        MMIO32(addr) = (MMIO32(addr) & 0xffffff00u) | 0x64u;
        MMIO32(addr) = (MMIO32(addr) & 0xff00ffffu) | 0x00640000u;
    }

    for (uintptr_t addr = 0x60031090u; addr <= 0x6003109cu; addr += 4u) {
        MMIO32(addr) = (MMIO32(addr) & 0xffffff80u) | 0x0du;
    }

    MMIO32(0x60031000u) |= 0x0fu;
    MMIO32(0x600310e0u) = (MMIO32(0x600310e0u) & 0xfc00ffffu) | 0x01be0000u;
    MMIO32(0x600310e0u) = (MMIO32(0x600310e0u) & 0xfffffe00u) | 0xfau;
    MMIO32(0x60031070u) = 0u;
    MMIO32(0x60031074u) |= 0x1020u;
    MMIO32(0x60031078u) = 0x0cc00100u;
    MMIO32(0x60031078u) = (MMIO32(0x60031078u) & 0xfff8ffffu) | 0x10000u;
    MMIO32(0x60031094u) = 0x00020202u;
    MMIO32(0x60031098u) = 0x0f020202u;
    MMIO32(0x6003109cu) = 0x0f020202u;

    /* The relocation addresses the symbol itself, not the pointer it holds. */
    uint32_t opt = *(const volatile uint8_t *)
        ((uintptr_t)&sdk_cfg_priv_opts + 0x3au);
    MMIO32(0x60011050u) = (MMIO32(0x60011050u) & 0xfffff800u)
                        | (((100u - opt) << 3) & 0x7f8u);

    const uint8_t *cfg = rf_get_config();
    if (cfg[17] == 0u) {
        MMIO32(0x60011868u) &= 0xffffc7dfu;
    } else {
        cfg = rf_get_config();
        uint32_t bits = (cfg[17] & 2u) ? 0x3820u : 0x3800u;
        MMIO32(0x60011868u) |= bits;
    }

    cfg = rf_get_config();
    if (cfg[25] != 1u) {
        return (uint32_t)(uintptr_t)cfg;
    }

    cfg = rf_get_config();
    return bt_bb_tx_cca_set(1u, 256u - cfg[18],
                            0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u);
}
