#include <stdint.h>
#include "phy/regs.h"

#define PHY_DIG_REGISTERS(X) \
    X( 0, (DR_REG_NRX_BASE + 0x10cu))       \
    X( 1, (DR_REG_NRX_BASE + 0xcu))       \
    X( 2, (DR_REG_NRX_BASE + 0x108u))       \
    X( 3, (DR_REG_NRX_BASE + 0x104u))       \
    X( 4, (PHY_AGC_BASE + 0x74u))       \
    X( 5, (PHY_AGC_BASE + 0x11cu))       \
    X( 6, (DR_REG_FE_BASE + 0xb0u))       \
    X( 7, (DR_REG_FE_BASE + 0xb4u))       \
    X( 8, (DR_REG_FE_BASE + 0xb8u))       \
    X( 9, (DR_REG_FE_BASE + 0xbcu))       \
    X(10, (PHY_BRX_BASE + 0x60u))       \
    X(11, (PHY_BRX_BASE + 0x7cu))       \
    X(12, (PHY_AGC_BASE + 0x2cu))       \
    X(13, (PHY_AGC_BASE + 0x18u))       \
    X(14, (PHY_AGC_BASE + 0x1cu))       \
    X(15, (PHY_AGC_BASE + 0x10u))       \
    X(16, (PHY_AGC_BASE + 0x14u))       \
    X(17, (PHY_AGC_BASE + 0x44u))       \
    X(18, (PHY_AGC_BASE + 0x108u))       \
    X(19, (PHY_AGC_BASE + 0xccu))       \
    X(20, (PHY_AGC_BASE + 0x124u))

__attribute__((section(".iram1")))
uint32_t rom_phy_dig_reg_backup(uint32_t backup, uint32_t buffer_addr)
{
    volatile uint32_t *buffer = (volatile uint32_t *)(uintptr_t)buffer_addr;

    if (backup != 0u) {
#define SAVE(index, addr) \
        buffer[index] = *(volatile uint32_t *)(uintptr_t)(addr);
        PHY_DIG_REGISTERS(SAVE)
#undef SAVE
    } else {
#define RESTORE(index, addr) \
        *(volatile uint32_t *)(uintptr_t)(addr) = buffer[index];
        PHY_DIG_REGISTERS(RESTORE)
#undef RESTORE
    }

    return 21u;
}

#undef PHY_DIG_REGISTERS
