/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_hw_freq.o .text.pll_cap_mem_update. */
#include <stdint.h>

#define REG(addr) (*(volatile uint32_t *)(addr))
#define PLL_MEM_CTRL 0x6000e0c4u
#define PLL_MEM_RDATA 0x6000e0c0u
#define PLL_MEM_WDATA 0x6000e148u

/* Add a signed adjustment to the 9-bit cap code of each of the 85 PLL cap memory entries. */
void pll_cap_mem_update(uint32_t adjustment)
{
    int16_t adj = (int16_t)adjustment;
    uint32_t idx = 0;
    int n;

    for (n = 0; n < 85; n++) {
        REG(PLL_MEM_CTRL) = (REG(PLL_MEM_CTRL) & 0xffffff00u) | idx;
        uint32_t v = REG(PLL_MEM_RDATA);
        idx += 3;
        uint16_t cap = (uint16_t)(((((v >> 12) & 1u) << 8) | (v & 0xffu)) + (uint32_t)adj);
        uint32_t w = (uint32_t)(((int32_t)(int16_t)cap >> 8) << 12) | ((v & 0xef00u) | (cap & 0xffu));
        REG(PLL_MEM_WDATA) = w;
        REG(PLL_MEM_CTRL) = REG(PLL_MEM_CTRL) | 0x200u;
        REG(PLL_MEM_CTRL) = REG(PLL_MEM_CTRL) & 0xfffffdffu;
    }
}
