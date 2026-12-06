/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_reg.o .iram1 rom_phy_freq_mem_backup. */
#include <stdint.h>

#define FREQ_MEM_ADDR  (*(volatile uint32_t *)0x6000e0c4)
#define FREQ_MEM_RDATA (*(volatile uint32_t *)0x6000e0c0)
#define FREQ_MEM_WDATA (*(volatile uint32_t *)0x6000e148)

/* Backs up (mode != 0) or restores (mode == 0) 85 pairs of frequency-memory words. */
void rom_phy_freq_mem_backup(uint32_t mode, uint32_t buffer_addr)
{
    uint32_t base = FREQ_MEM_ADDR & 0xfffffd00;
    uint32_t *mem = (uint32_t *)buffer_addr;
    uint8_t backup = (uint8_t)mode;
    uint32_t idx = 0;
    int n;

    for (n = 0; n < 85; n++) {
        uint32_t a0 = base | idx;
        uint32_t a1 = (idx + 1) | base;

        FREQ_MEM_ADDR = a0;
        if (backup) {
            mem[0] = FREQ_MEM_RDATA;
            FREQ_MEM_ADDR = a1;
            mem[1] = FREQ_MEM_RDATA;
        } else {
            FREQ_MEM_WDATA = mem[0];
            FREQ_MEM_ADDR = a0 | 0x200;
            FREQ_MEM_ADDR = a0;
            FREQ_MEM_ADDR = a1;
            FREQ_MEM_WDATA = mem[1];
            FREQ_MEM_ADDR = a1 | 0x200;
            FREQ_MEM_ADDR = a1;
        }
        idx += 3;
        mem += 2;
    }
}
