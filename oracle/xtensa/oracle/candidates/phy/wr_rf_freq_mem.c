/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_hw_freq.o .text.wr_rf_freq_mem. */
#include <stdint.h>

#define FREQ_MEM_CTRL (*(volatile uint32_t *)0x6000e0c4)
#define FREQ_MEM_DATA (*(volatile uint32_t *)0x6000e148)

void wr_rf_freq_mem(uint32_t index, uint32_t data_addr)
{
    const uint32_t *data = (const uint32_t *)data_addr;
    uint8_t base = (uint8_t)((uint8_t)index * 3);
    uint8_t i;

    for (i = 0; i != 3; i++) {
        uint32_t ctrl = FREQ_MEM_CTRL;
        uint32_t word = data[i];
        FREQ_MEM_CTRL = (ctrl & 0xffffff00u) | (uint8_t)(base + i);
        FREQ_MEM_DATA = word;
        FREQ_MEM_CTRL = FREQ_MEM_CTRL | 0x200;
        FREQ_MEM_CTRL = FREQ_MEM_CTRL & 0xfffffdffu;
    }
}
